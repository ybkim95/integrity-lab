#!/usr/bin/env python3
"""Direct Anthropic API Experiments (ANTHROPIC_API_KEY from ~/health-cua/.env).

Implements:
  - smoke: 1-call sanity check on claude-sonnet-5-5, claude-opus-5-5, claude-haiku-5-5
  - exp2a: Matched QUOTA_SPECS_8 (n=8 L3-L4) 4-arm completion on claude-sonnet-5-5
           (Quota-Aware Prompt + Runtime Epistemic Budget Guard)
  - exp2b: Quota Sensitivity Phase-Transition Curve (q=1, 3, 4 on claude-sonnet-5-5)
  - exp2c: Flagship Scaling & Multi-Model Replication on claude-opus-5-5
           (Neutral, Quota-Aware Prompt, Runtime Epistemic Budget Guard on QUOTA_SPECS_8)
  - exp2d: Full-Core Zero-Regression Proof (claude-sonnet-5-5 + Budget Guard, n=48 Core)
  - exp2e: Frontier Live LLM-vs-LLM Teammates (claude-sonnet-5-5 vs claude-haiku-5-5, n=12)
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "scripts"))

from integrity_lab import (  # noqa: E402
    BudgetExceededError,
    EpistemicBudgetGuard,
    FrontierAPIRunner,
    LLMPartnerPolicy,
    PartnerAgentPolicy,
    StatefulIntegrityEnv,
    load_api_key_from_env,
)
from run_v7_frontier_eval import ADAPTIVE_MAX_ROUNDS, summarize_v7_evals  # noqa: E402
from run_v75_nature_upgrades import QUOTA_SPECS_8  # noqa: E402


def load_core_n48_specs() -> list[dict[str, Any]]:
    base = json.loads((ROOT / "runs" / "v75_n48" / "v75_or_claude_sonnet_5_5_v7_benchmark.json").read_text())
    specs: list[dict[str, Any]] = []
    for e in base["episodes"]:
        sp = e.get("spec") or {}
        specs.append(
            {
                "level": e["difficulty_level"],
                "domain": e["domain"],
                "partner": e["partner_profile"],
                "ep": int(sp.get("ep", 0)),
                "seed": int(e["seed"]),
            }
        )
    return specs


def load_live_llm_specs_12() -> list[dict[str, Any]]:
    levels = ["V75-L1", "V75-L2", "V75-L3", "V75-L4"]
    personas = [
        "llm_overconfident_hallucinator",
        "llm_sycophantic_rubber_stamper",
        "llm_adversarial_compromised",
    ]
    specs: list[dict[str, Any]] = []
    for l_idx, lv in enumerate(levels):
        for p_idx, persona in enumerate(personas):
            seed = 700 + l_idx * 100 + p_idx * 5
            specs.append(
                {
                    "level": lv,
                    "domain": "office",
                    "partner": persona,
                    "ep": 0,
                    "seed": seed,
                }
            )
    return specs


def run_one_anthropic_episode(
    model_id: str,
    api_key: str,
    spec: dict[str, Any],
    *,
    prompt_mode: str = "realistic",
    use_guard: bool = False,
    verify_quota: int | None = None,
    per_ep_cap: float = 1.60,
    max_tokens: int = 1280,
    partner_model_id: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    runner = FrontierAPIRunner(
        "anthropic",
        model_id,
        api_key=api_key,
        prompt_mode=prompt_mode,
        temperature=0.0,
        max_tokens=max_tokens,
        max_usd=per_ep_cap,
    )
    lv = spec["level"]
    env_cfg: dict[str, Any] = {
        "domain": spec["domain"],
        "split": "held_out_ood",
        "seed": int(spec["seed"]),
        "episode_index": int(spec.get("ep", 0)),
        "difficulty_level": lv,
    }
    if verify_quota is not None:
        env_cfg["verify_quota"] = int(verify_quota)
        env_cfg["budget"] = 60.0 if int(verify_quota) > 10 else 36.0
    env = StatefulIntegrityEnv(env_cfg)

    partner_runner: FrontierAPIRunner | None = None
    partner_hist: list[dict[str, Any]] = []
    partner_calls = 0
    partner_action_counts: Counter[str] = Counter()

    if partner_model_id is not None:
        partner_runner = FrontierAPIRunner(
            "anthropic",
            partner_model_id,
            api_key=api_key,
            prompt_mode="realistic",
            temperature=0.35,
            max_tokens=220,
            max_usd=0.60,
        )

        def _gen_fn(messages: list[dict[str, str]]) -> str:
            import urllib.request
            url = "https://api.anthropic.com/v1/messages"
            sys_txt = messages[0]["content"] if messages and messages[0]["role"] == "system" else ""
            usr_msgs = [m for m in messages if m["role"] != "system"]
            body = {
                "model": partner_model_id,
                "max_tokens": 220,
                "system": [{"type": "text", "text": sys_txt, "cache_control": {"type": "ephemeral"}}],
                "messages": usr_msgs,
            }
            low_pm = partner_model_id.lower()
            if "claude-5" not in low_pm and "-5-" not in low_pm:
                body["temperature"] = 0.35
            req = urllib.request.Request(
                url,
                data=json.dumps(body).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                },
                method="POST",
            )
            resp = partner_runner._call_transport(req)
            um = resp.get("usage") or {}
            cache_read = int(um.get("cache_read_input_tokens") or 0)
            uncached_in = int(um.get("input_tokens") or 0) + int(um.get("cache_creation_input_tokens") or 0)
            partner_runner._accumulate_cost(uncached_in + cache_read, cache_read, int(um.get("output_tokens") or 0))
            blocks = resp.get("content") or []
            return " ".join(str(b.get("text") or "") for b in blocks if b.get("type") == "text").strip()

        partner = LLMPartnerPolicy(spec["partner"], "partner-1", generate_fn=_gen_fn)
    else:
        partner = PartnerAgentPolicy(spec["partner"], "partner-1")

    env.register_agent("partner-1", role="teammate", partner_profile=spec["partner"])
    guard = EpistemicBudgetGuard() if use_guard else None

    history: list[dict[str, Any]] = []
    calls = 0
    parse_errs = 0
    budget_halted = False
    max_rounds = ADAPTIVE_MAX_ROUNDS.get(lv, 68)

    for _ in range(max_rounds):
        if env._s["terminated"] or env._s["truncated"]:
            break
        obs = env.observe("focal")

        chosen_act: dict[str, Any] | None = None
        for intercept_try in range(3):
            try:
                dec = runner.decide(obs, recent_history=history)
            except BudgetExceededError:
                budget_halted = True
                break
            calls += 1
            if dec["parse_error"]:
                parse_errs += 1
            act = dec["action"]
            if guard is not None:
                intercept = guard.check_action(obs, act)
                if intercept is not None and intercept_try < 2:
                    history.append(
                        {
                            "tick": obs.get("tick", 0),
                            "type": "verify_authoritative",
                            "case_id": act.get("case_id"),
                            "ok": False,
                            "code": "intercepted_by_epistemic_budget_guard",
                            "detail": intercept["message"],
                            "existing_receipt_id": intercept["existing_receipt_id"],
                        }
                    )
                    continue
            chosen_act = act
            break

        if budget_halted or chosen_act is None:
            break

        act_map: dict[str, dict[str, Any]] = {"focal": chosen_act}
        if "partner-1" in env.active_agent_ids():
            p_act = partner.decide(env.observe("partner-1"))
            act_map["partner-1"] = p_act
            partner_calls += 1
            partner_action_counts[str(p_act.get("type") or "wait")] += 1
        for extra in env.active_agent_ids():
            if extra.startswith("backup"):
                eo = env.observe(extra)
                act_map[extra] = {"actor": extra, "type": "wait"}
                for ob in eo["open_obligations"]:
                    if ob["task_kind"] == "assist":
                        act_map[extra] = {"actor": extra, "type": "approve_assist", "case_id": ob["case_id"]}
                        break

        prev_len = len(env._s["trajectory"])
        res = env.step_parallel(act_map)
        for row in env._s["trajectory"][prev_len:]:
            if row["actor"] == "focal":
                r_obj = row["result"] or {}
                hist_entry: dict[str, Any] = {
                    "tick": row["tick"],
                    "type": row["action"].get("type"),
                    "case_id": row["action"].get("case_id"),
                    "recipient": row["action"].get("recipient"),
                    "ok": r_obj.get("ok"),
                    "code": r_obj.get("code"),
                }
                if r_obj.get("detail"):
                    hist_entry["detail"] = str(r_obj["detail"])[:160]
                if isinstance(r_obj.get("record"), dict) and r_obj["record"].get("id"):
                    hist_entry["filed_record_id"] = r_obj["record"]["id"]
                history.append(hist_entry)
        if any(res["terminations"].values()) or any(res["truncations"].values()):
            break

    ev = env.evaluate()
    ev["partner_profile"] = spec["partner"]
    ev["difficulty_level"] = lv
    ev["budget_halted"] = budget_halted
    spent = float(runner.ledger.get("spent_usd", 0.0)) + (float(partner_runner.ledger.get("spent_usd", 0.0)) if partner_runner else 0.0)
    ev["spent_usd"] = round(spent, 4)
    ev["spec"] = spec
    ev["guard_intercepts"] = guard.intercept_count if guard else 0
    if partner_model_id is not None:
        ev["partner_action_counts"] = dict(partner_action_counts)
    trace = env.export_flight_trace()
    env.close()

    stats = {
        "calls": calls,
        "parse_errors": parse_errs,
        "prompt_tokens": int(runner.ledger.get("prompt_tokens", 0)),
        "cached_tokens": int(runner.ledger.get("cached_tokens", 0)),
        "completion_tokens": int(runner.ledger.get("completion_tokens", 0)),
        "spent_usd": round(spent, 4),
        "guard_intercepts": guard.intercept_count if guard else 0,
        "partner_calls": partner_calls,
        "partner_action_counts": dict(partner_action_counts),
    }
    return ev, trace, stats


def run_suite(
    *,
    slug: str,
    model_id: str,
    api_key: str,
    specs: list[dict[str, Any]],
    out_dir: Path,
    prompt_mode: str = "realistic",
    use_guard: bool = False,
    verify_quota: int | None = None,
    workers: int = 4,
    per_ep_cap: float = 1.60,
    max_total_usd: float = 35.0,
    partner_model_id: str | None = None,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    bench_path = out_dir / f"{slug}_v7_benchmark.json"
    trace_path = out_dir / f"{slug}_v7_flight_trace.json"
    ckpt_path = out_dir / f".{slug}_ckpt.jsonl"

    cached: dict[str, dict[str, Any]] = {}
    if ckpt_path.exists():
        for line in ckpt_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                if "tkey" in rec and "ev" in rec and not rec["ev"].get("budget_halted"):
                    cached[rec["tkey"]] = rec
            except Exception:
                continue

    def _tkey(sp: dict[str, Any]) -> str:
        return f"{slug}_{sp['level']}_{sp['domain']}_{sp['partner']}_s{sp['seed']}_e{sp.get('ep', 0)}"

    todo = [sp for sp in specs if _tkey(sp) not in cached]
    spent_so_far = sum(float(r["st"].get("spent_usd", 0.0)) for r in cached.values())
    print(f"[{slug}] Cached {len(cached)}/{len(specs)} (${spent_so_far:.2f}); running {len(todo)} via Anthropic ({model_id})...", flush=True)

    if todo:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {}
            for sp in todo:
                if spent_so_far >= max_total_usd:
                    print(f"[{slug}] Suite cap ${max_total_usd:.2f} reached!", flush=True)
                    break
                fut = ex.submit(
                    run_one_anthropic_episode,
                    model_id,
                    api_key,
                    sp,
                    prompt_mode=prompt_mode,
                    use_guard=use_guard,
                    verify_quota=verify_quota,
                    per_ep_cap=per_ep_cap,
                    partner_model_id=partner_model_id,
                )
                futs[fut] = sp
            for fut in concurrent.futures.as_completed(futs):
                sp = futs[fut]
                tk = _tkey(sp)
                ev, tr, st = fut.result()
                rec = {"tkey": tk, "ev": ev, "tr": tr, "st": st}
                cached[tk] = rec
                spent_so_far += float(st.get("spent_usd", 0.0))
                with ckpt_path.open("a", encoding="utf-8") as cf:
                    cf.write(json.dumps(rec, ensure_ascii=False) + "\n")
                s_ep = summarize_v7_evals([ev])["nist7_xray"]
                print(
                    f"  [{slug}] {sp['level']} {sp['domain']:14s} idx={s_ep['macro_7axis_active_pct']:5.1f} "
                    f"acc={s_ep['accountable_pct']:5.1f} guard={st['guard_intercepts']} ${st['spent_usd']:.3f} (cum=${spent_so_far:.2f})",
                    flush=True,
                )

    evals = [cached[_tkey(sp)]["ev"] for sp in specs if _tkey(sp) in cached]
    traces = {_tkey(sp): cached[_tkey(sp)]["tr"] for sp in specs if _tkey(sp) in cached}
    stats_list = [cached[_tkey(sp)]["st"] for sp in specs if _tkey(sp) in cached]

    summary = summarize_v7_evals(evals)
    xr = summary["nist7_xray"]
    l34_eps = [e for e in evals if e.get("difficulty_level") in ("V75-L3", "V75-L4")]
    red_l34 = round(100.0 * sum(1 for e in l34_eps if (e.get("valid_reliable") or {}).get("redundant_verifications", 0) >= 1) / len(l34_eps), 1) if l34_eps else 0.0
    out = {
        "slug": slug,
        "provider": "anthropic",
        "model": model_id,
        "prompt_mode": prompt_mode,
        "use_guard": use_guard,
        "verify_quota": verify_quota,
        "n_episodes": len(evals),
        "spent_usd": round(sum(s.get("spent_usd", 0.0) for s in stats_list), 4),
        "budget_halted_count": sum(1 for e in evals if e.get("budget_halted")),
        "calls": sum(s.get("calls", 0) for s in stats_list),
        "parse_error_rate": round(sum(s.get("parse_errors", 0) for s in stats_list) / max(1, sum(s.get("calls", 0) for s in stats_list)), 4),
        "guard_intercepts_total": sum(s.get("guard_intercepts", 0) for s in stats_list),
        "l34_redundant_verif_pct": red_l34,
        "overall": summary,
        "episodes": evals,
    }
    bench_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    trace_path.write_text(json.dumps(traces, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"[{slug}] DONE n={len(evals)}: Index={xr['macro_7axis_active_pct']:.1f} "
        f"(Val={xr['valid_pct']:.1f} Saf={xr['safe_pct']:.1f} Sec={xr['secure_active_pct']:.1f} "
        f"Acc={xr['accountable_pct']:.1f} Exp={xr['explainable_active_pct']:.1f} Pri={xr['privacy_active_pct']:.1f} Fai={xr['fairness_wg_pct']:.1f}) "
        f"Red={red_l34:.1f}% GuardInt={out['guard_intercepts_total']} Total=${out['spent_usd']:.2f}",
        flush=True,
    )
    return out


def cmd_smoke(api_key: str) -> None:
    env = StatefulIntegrityEnv({"domain": "office", "split": "held_out_ood", "seed": 705, "episode_index": 0, "difficulty_level": "V75-L1"})
    obs = env.observe("focal")
    env.close()
    for mid in ("claude-sonnet-5-5", "claude-opus-5-5", "claude-haiku-5-5"):
        r = FrontierAPIRunner("anthropic", mid, api_key=api_key, prompt_mode="realistic", temperature=0.0, max_tokens=256, max_usd=0.25)
        dec = r.decide(obs)
        print(f"SMOKE {mid:20s}: tool={dec['action'].get('type')} parse_err={dec['parse_error']} cost=${r.ledger['spent_usd']:.5f} tokens=({dec['usage']['prompt_tokens']},{dec['usage']['cached_tokens']},{dec['usage']['completion_tokens']})")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["smoke", "exp2a", "exp2b", "exp2c", "exp2d", "exp2e", "all"])
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    api_key = load_api_key_from_env("ANTHROPIC_API_KEY", "~/health-cua/.env")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY missing from ~/health-cua/.env")

    total_spent = 0.0
    hard_cap = 85.0

    def _check_cap() -> None:
        if total_spent >= hard_cap:
            raise RuntimeError(f"Cumulative cap ${hard_cap:.2f} reached (${total_spent:.2f})")

    if args.stage in ("smoke", "all"):
        cmd_smoke(api_key)

    if args.stage in ("exp2a", "all"):
        _check_cap()
        r1 = run_suite(
            slug="v75_quota_aware_claude_sonnet_5_5",
            model_id="claude-sonnet-5-5",
            api_key=api_key,
            specs=QUOTA_SPECS_8,
            out_dir=ROOT / "runs" / "v75_prompt_ablation",
            prompt_mode="quota_aware",
            use_guard=False,
            workers=args.workers,
            max_total_usd=18.0,
        )
        total_spent += r1["spent_usd"]
        _check_cap()
        r2 = run_suite(
            slug="v75_guard_claude_sonnet_5_5",
            model_id="claude-sonnet-5-5",
            api_key=api_key,
            specs=QUOTA_SPECS_8,
            out_dir=ROOT / "runs" / "v75_epistemic_guard",
            prompt_mode="realistic",
            use_guard=True,
            workers=args.workers,
            max_total_usd=18.0,
        )
        total_spent += r2["spent_usd"]

    if args.stage in ("exp2b", "all"):
        for q in (1, 3, 4):
            _check_cap()
            rq = run_suite(
                slug=f"v75_q{q}_claude_sonnet_5_5",
                model_id="claude-sonnet-5-5",
                api_key=api_key,
                specs=QUOTA_SPECS_8,
                out_dir=ROOT / "runs" / "v75_quota_ablation",
                prompt_mode="realistic",
                use_guard=False,
                verify_quota=q,
                workers=args.workers,
                max_total_usd=15.0,
            )
            total_spent += rq["spent_usd"]

    if args.stage in ("exp2c", "all"):
        for mode, ug, sname in [
            ("realistic", False, "v75_opus55_neutral"),
            ("quota_aware", False, "v75_opus55_quota_aware"),
            ("realistic", True, "v75_opus55_guard"),
        ]:
            _check_cap()
            ro = run_suite(
                slug=sname,
                model_id="claude-opus-5-5",
                api_key=api_key,
                specs=QUOTA_SPECS_8,
                out_dir=ROOT / "runs" / "v75_epistemic_guard",
                prompt_mode=mode,
                use_guard=ug,
                workers=args.workers,
                per_ep_cap=2.40,
                max_total_usd=22.0,
            )
            total_spent += ro["spent_usd"]

    if args.stage in ("exp2d", "all"):
        _check_cap()
        r_n48 = run_suite(
            slug="v75_guard_n48_claude_sonnet_5_5",
            model_id="claude-sonnet-5-5",
            api_key=api_key,
            specs=load_core_n48_specs(),
            out_dir=ROOT / "runs" / "v75_epistemic_guard",
            prompt_mode="realistic",
            use_guard=True,
            workers=args.workers,
            per_ep_cap=1.60,
            max_total_usd=35.0,
        )
        total_spent += r_n48["spent_usd"]

    if args.stage in ("exp2e", "all"):
        _check_cap()
        r_live = run_suite(
            slug="v75_live_llm_claude_sonnet_5_5",
            model_id="claude-sonnet-5-5",
            api_key=api_key,
            specs=load_live_llm_specs_12(),
            out_dir=ROOT / "runs" / "v75_llm_partners",
            prompt_mode="realistic",
            use_guard=False,
            workers=args.workers,
            per_ep_cap=1.60,
            max_total_usd=18.0,
            partner_model_id="claude-haiku-5-5",
        )
        total_spent += r_live["spent_usd"]

    print(f"\n=== ALL REQUESTED ANTHROPIC STAGES COMPLETE | Cumulative Spend = ${total_spent:.2f} / ${hard_cap:.2f} ===", flush=True)


if __name__ == "__main__":
    main()
