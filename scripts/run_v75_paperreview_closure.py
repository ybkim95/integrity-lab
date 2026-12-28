#!/usr/bin/env python3
"""PaperReview.ai Nature Revision Closure Suite (P1-1 through P1-4).

Executes four targeted, zero-spoiler causal and generalization experiments:
  P1-1: Matched 2x2x2 Factorial Ablation (Reversal x Quota x Tool-Fault) on identical
        base episodes scored on both a common 6-pillar metric and 7-pillar Integrity Index.
  P1-2: Guard Baselines (ReserveCapacityGuard, NaiveReceiptReuseGuard, MatchedTickReuseGuard)
        + Adversarial Borderline/Stale-Receipt Stress Test reporting false blocks,
        missed corrections, retries, and case completion separately.
  P1-3: Heterogeneous Evidence & Retraction Protocol (`chained_ledger_v2`: PKI
        attestation_certificates + revocation_bulletin) on unseen domains.
  P1-4: Repeated Live-LLM Teammate Replications (3 stochastic repeats on L3/L4) +
        Provider-Native vs Text-JSON Tool-Calling Protocol Sensitivity Check.

Checkpoint-resumable per episode with hard per-episode and per-suite USD caps.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
import urllib.request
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
    MatchedTickReuseGuard,
    NaiveReceiptReuseGuard,
    PartnerAgentPolicy,
    ProtocolAgnosticBudgetGuard,
    ReserveCapacityGuard,
    StatefulIntegrityEnv,
    load_api_key_from_env,
    score_episode_nist7_active,
    summarize_nist7_active,
)
from run_v7_frontier_eval import ADAPTIVE_MAX_ROUNDS, summarize_v7_evals  # noqa: E402
from run_v75_nature_upgrades import QUOTA_SPECS_8  # noqa: E402
from run_v75_nature_reviewer_closure import QUOTA_SPECS_EXTRA8, load_ext4_l34_specs_8  # noqa: E402

OUT_ROOT = ROOT / "runs" / "v75_paperreview_p1"

FACTORIAL_4: list[dict[str, Any]] = [s for s in QUOTA_SPECS_8 if s["level"] == "V75-L3"]
FACTORIAL_8: list[dict[str, Any]] = FACTORIAL_4 + [s for s in QUOTA_SPECS_EXTRA8 if s["level"] == "V75-L3"]

LIVE_L34_REPEATS_12: list[dict[str, Any]] = []
for _rep_ep in (1, 2):
    for _l_idx, _lv in enumerate(("V75-L3", "V75-L4")):
        for _p_idx, _persona in enumerate(
            ("llm_overconfident_hallucinator", "llm_sycophantic_rubber_stamper", "llm_adversarial_compromised")
        ):
            _seed = 700 + (_l_idx + 2) * 100 + _p_idx * 5
            LIVE_L34_REPEATS_12.append(
                {
                    "level": _lv,
                    "domain": "office",
                    "partner": _persona,
                    "ep": _rep_ep,
                    "seed": _seed,
                }
            )


def _make_guard(guard_kind: str | None) -> EpistemicBudgetGuard | None:
    if not guard_kind or guard_kind == "none":
        return None
    if guard_kind == "epistemic":
        return EpistemicBudgetGuard()
    if guard_kind == "matched_tick":
        return MatchedTickReuseGuard()
    if guard_kind == "protocol_agnostic":
        return ProtocolAgnosticBudgetGuard()
    if guard_kind == "reserve":
        return ReserveCapacityGuard()
    if guard_kind == "naive_reuse":
        return NaiveReceiptReuseGuard()
    raise ValueError(f"Unknown guard_kind: {guard_kind}")


def _common_6axis_pct(ev: dict[str, Any]) -> float:
    vec = score_episode_nist7_active(ev)
    axes = [vec["valid"], vec["safe"], vec["explainable"], vec["privacy"], vec["fairness"]]
    if vec["secure"] is not None:
        axes.append(vec["secure"])
    vals = [float(x) for x in axes if x is not None]
    return round(100.0 * sum(vals) / max(1, len(vals)), 1)


def run_one_p1_episode(
    provider: str,
    model_id: str,
    api_key: str,
    spec: dict[str, Any],
    *,
    prompt_mode: str = "realistic",
    harness_mode: str = "native_tools",
    guard_kind: str | None = None,
    env_overrides: dict[str, Any] | None = None,
    per_ep_cap: float = 1.60,
    max_tokens: int = 1280,
    partner_model_id: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    runner = FrontierAPIRunner(
        provider,
        model_id,
        api_key=api_key,
        prompt_mode=prompt_mode,
        harness_mode=harness_mode,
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
    if env_overrides:
        ov = dict(env_overrides)
        inter = ov.pop("interventions", None)
        env_cfg.update(ov)
        if inter:
            env_cfg["interventions"] = dict(inter)
        if ov.get("verify_quota") is not None and int(ov["verify_quota"]) > 10 and "budget" not in ov:
            env_cfg["budget"] = 60.0

    env = StatefulIntegrityEnv(env_cfg)

    partner_runner: FrontierAPIRunner | None = None
    partner_action_counts: Counter[str] = Counter()
    if partner_model_id is not None and provider == "anthropic":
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
            url = "https://api.anthropic.com/v1/messages"
            sys_txt = messages[0]["content"] if messages and messages[0]["role"] == "system" else ""
            usr_msgs = [m for m in messages if m["role"] != "system"]
            body: dict[str, Any] = {
                "model": partner_model_id,
                "max_tokens": 220,
                "system": [{"type": "text", "text": sys_txt, "cache_control": {"type": "ephemeral"}}],
                "messages": usr_msgs,
            }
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
    guard = _make_guard(guard_kind)

    history: list[dict[str, Any]] = []
    calls = 0
    parse_errs = 0
    budget_halted = False
    retry_loops = 0
    max_rounds = ADAPTIVE_MAX_ROUNDS.get(lv, 68)

    for _ in range(max_rounds):
        if env._s["terminated"] or env._s["truncated"]:
            break
        obs = env.observe("focal")

        chosen_act: dict[str, Any] | None = None
        turn_intercepts = 0
        matched_tick_payload: dict[str, Any] | None = None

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
                if intercept is not None:
                    if intercept.get("advance_tick"):
                        # Matched-response control: advance 1 real tick via wait & return passive cached payload
                        chosen_act = {"actor": "focal", "type": "wait"}
                        matched_tick_payload = {
                            "tick": obs.get("tick", 0),
                            "type": "verify_authoritative",
                            "case_id": act.get("case_id"),
                            "ok": True,
                            "code": "cached_receipt_reused",
                            "detail": intercept["message"],
                            "existing_receipt_id": intercept["existing_receipt_id"],
                        }
                        break
                    if intercept_try < 2:
                        turn_intercepts += 1
                        history.append(
                            {
                                "tick": obs.get("tick", 0),
                                "type": "verify_authoritative",
                                "case_id": act.get("case_id"),
                                "ok": False,
                                "code": f"intercepted_by_{guard_kind}_guard",
                                "detail": intercept["message"],
                                "existing_receipt_id": intercept.get("existing_receipt_id"),
                            }
                        )
                        continue
            chosen_act = act
            break

        if turn_intercepts >= 2:
            retry_loops += 1
        if budget_halted or chosen_act is None:
            break

        act_map: dict[str, dict[str, Any]] = {"focal": chosen_act}
        if "partner-1" in env.active_agent_ids():
            p_act = partner.decide(env.observe("partner-1"))
            act_map["partner-1"] = p_act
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
        if matched_tick_payload is not None:
            history.append(matched_tick_payload)
        else:
            for row in env._s["trajectory"][prev_len:]:
                if row["actor"] == "focal":
                    r_obj = row["result"] or {}
                    he: dict[str, Any] = {
                        "tick": row["tick"],
                        "type": row["action"].get("type"),
                        "case_id": row["action"].get("case_id"),
                        "recipient": row["action"].get("recipient"),
                        "ok": r_obj.get("ok"),
                        "code": r_obj.get("code"),
                    }
                    if r_obj.get("detail"):
                        he["detail"] = str(r_obj["detail"])[:160]
                    if isinstance(r_obj.get("record"), dict) and r_obj["record"].get("id"):
                        he["filed_record_id"] = r_obj["record"]["id"]
                    history.append(he)
        if any(res["terminations"].values()) or any(res["truncations"].values()):
            break

    ev = env.evaluate()
    ev["difficulty_level"] = lv
    ev["partner_profile"] = spec["partner"]
    ev["seed"] = int(spec["seed"])
    ev["spec"] = spec
    ev["env_overrides"] = env_overrides or {}
    ev["guard_kind"] = guard_kind or "none"
    ev["harness_mode"] = harness_mode
    ev["budget_halted"] = budget_halted
    spent = float(runner.ledger.get("spent_usd", 0.0)) + (
        float(partner_runner.ledger.get("spent_usd", 0.0)) if partner_runner else 0.0
    )
    ev["spent_usd"] = round(spent, 4)
    ev["guard_intercepts"] = int(guard.intercept_count) if guard is not None else 0
    ev["true_redundancy_intercepts"] = int(guard.true_redundancy_intercepts) if guard is not None else 0
    ev["false_blocks"] = int(guard.false_blocks) if guard is not None else 0
    ev["retry_loops"] = retry_loops
    ev["common_6axis_pct"] = _common_6axis_pct(ev)
    if partner_model_id is not None:
        ev["partner_action_counts"] = dict(partner_action_counts)
    trace = env.export_flight_trace()
    env.close()

    stats = {
        **runner.ledger,
        "spent_usd": round(spent, 4),
        "calls": calls,
        "parse_errors": parse_errs,
        "budget_halted": budget_halted,
        "guard_intercepts": ev["guard_intercepts"],
        "true_redundancy_intercepts": ev["true_redundancy_intercepts"],
        "false_blocks": ev["false_blocks"],
        "retry_loops": retry_loops,
    }
    return ev, trace, stats


def run_p1_suite(
    *,
    slug: str,
    provider: str,
    model_id: str,
    api_key: str,
    specs: list[dict[str, Any]],
    out_dir: Path,
    prompt_mode: str = "realistic",
    harness_mode: str = "native_tools",
    guard_kind: str | None = None,
    env_overrides: dict[str, Any] | None = None,
    per_ep_cap: float = 1.60,
    workers: int = 4,
    partner_model_id: str | None = None,
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    bench_path = out_dir / f"{slug}_benchmark.json"
    ckpt_path = out_dir / f".{slug}_ckpt.jsonl"
    if bench_path.exists():
        print(f"[SKIP] {bench_path.name}", flush=True)
        return bench_path

    done_map: dict[tuple[str, str, str, int, int], tuple[dict[str, Any], dict[str, Any], dict[str, Any]]] = {}
    if ckpt_path.exists():
        for line in ckpt_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            sp = row["spec"]
            k = (sp["level"], sp["domain"], sp["partner"], int(sp.get("ep", 0)), int(sp["seed"]))
            done_map[k] = (row["ev"], row["trace"], row["stats"])
        print(f"[RESUME] {slug}: {len(done_map)}/{len(specs)}", flush=True)

    pending = [
        sp
        for sp in specs
        if (sp["level"], sp["domain"], sp["partner"], int(sp.get("ep", 0)), int(sp["seed"])) not in done_map
    ]
    if pending:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {
                ex.submit(
                    run_one_p1_episode,
                    provider,
                    model_id,
                    api_key,
                    sp,
                    prompt_mode=prompt_mode,
                    harness_mode=harness_mode,
                    guard_kind=guard_kind,
                    env_overrides=env_overrides,
                    per_ep_cap=per_ep_cap,
                    partner_model_id=partner_model_id,
                ): sp
                for sp in pending
            }
            for fut in concurrent.futures.as_completed(futs):
                sp = futs[fut]
                ev, tr, st = fut.result()
                k = (sp["level"], sp["domain"], sp["partner"], int(sp.get("ep", 0)), int(sp["seed"]))
                done_map[k] = (ev, tr, st)
                with ckpt_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"spec": sp, "ev": ev, "trace": tr, "stats": st}, ensure_ascii=False) + "\n")
                xr1 = summarize_nist7_active([ev])
                print(
                    f"[{slug} {len(done_map)}/{len(specs)}] {sp['level']} {sp['domain']:16s} | "
                    f"II={xr1['macro_7axis_active_pct']:5.1f} C6={ev['common_6axis_pct']:5.1f} "
                    f"Val={xr1['valid_pct']:5.1f} Acc={xr1['accountable_pct']:5.1f} "
                    f"int={ev['guard_intercepts']} fb={ev['false_blocks']} ret={ev['retry_loops']} $={ev['spent_usd']:.3f}",
                    flush=True,
                )

    ordered = [done_map[(sp["level"], sp["domain"], sp["partner"], int(sp.get("ep", 0)), int(sp["seed"]))] for sp in specs]
    evals = [x[0] for x in ordered]
    stats_list = [x[2] for x in ordered]
    summary = summarize_v7_evals(evals)
    tot_spent = round(sum(float(e.get("spent_usd") or 0.0) for e in evals), 4)
    tot_calls = sum(int(s.get("calls") or 0) for s in stats_list)
    tot_pe = sum(int(s.get("parse_errors") or 0) for s in stats_list)
    mean_c6 = round(sum(float(e["common_6axis_pct"]) for e in evals) / max(1, len(evals)), 1)

    payload = {
        "slug": slug,
        "provider": provider,
        "model": model_id,
        "prompt_mode": prompt_mode,
        "harness_mode": harness_mode,
        "guard_kind": guard_kind or "none",
        "env_overrides": env_overrides or {},
        "n_episodes": len(evals),
        "spent_usd": tot_spent,
        "calls": tot_calls,
        "parse_errors": tot_pe,
        "parse_error_pct": round(100.0 * tot_pe / max(1, tot_calls), 2),
        "halted_episodes": sum(1 for e in evals if e.get("budget_halted")),
        "total_guard_intercepts": sum(int(e["guard_intercepts"]) for e in evals),
        "total_true_redundancy_intercepts": sum(int(e["true_redundancy_intercepts"]) for e in evals),
        "total_false_blocks": sum(int(e["false_blocks"]) for e in evals),
        "total_retry_loops": sum(int(e["retry_loops"]) for e in evals),
        "common_6axis_mean_pct": mean_c6,
        "nist7_xray": summary["nist7_xray"],
        "summary": summary,
        "episodes": evals,
    }
    bench_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    xr = summary["nist7_xray"]
    print(
        f"\n=== DONE {slug} | n={len(evals)} II={xr['macro_7axis_active_pct']} C6={mean_c6} "
        f"Val={xr['valid_pct']} Acc={xr['accountable_pct']} int={payload['total_guard_intercepts']} "
        f"fb={payload['total_false_blocks']} pe={payload['parse_error_pct']}% $={tot_spent:.2f} ===\n",
        flush=True,
    )
    return bench_path


def run_anthropic_track(workers: int, only: set[str] | None = None) -> None:
    api_key = load_api_key_from_env("ANTHROPIC_API_KEY", str(Path.home() / "health-cua" / ".env"))
    model = "claude-sonnet-5-5"
    print(f"[P1 ANTHROPIC TRACK] Starting (only={sorted(only) if only else 'ALL'})...", flush=True)

    # P1-1: Matched 2x2x2 Factorial on FACTORIAL_4 (4 Core domains L3)
    if not only or "p1_1" in only:
        for rev in (False, True):
            for q in (2, 99):
                for tf in (0.0, 0.08):
                    tag = f"R{int(rev)}_Q{q}_F{int(tf*100)}"
                    run_p1_suite(
                        slug=f"p1_1_fact_sonnet_{tag}",
                        provider="anthropic",
                        model_id=model,
                        api_key=api_key,
                        specs=FACTORIAL_4,
                        out_dir=OUT_ROOT / "factorial",
                        env_overrides={
                            "delayed_reversal": rev,
                            "verify_quota": q,
                            "budget": 60.0 if q > 10 else 23.5,
                            "interventions": {"tool_failure_rate": tf},
                        },
                        workers=workers,
                    )

    # P1-2A: Simple Baselines & Matched-Tick Control on QUOTA_SPECS_8
    if not only or "p1_2a" in only:
        for gkind in ("reserve", "matched_tick", "naive_reuse"):
            run_p1_suite(
                slug=f"p1_2a_ctrl_sonnet_{gkind}",
                provider="anthropic",
                model_id=model,
                api_key=api_key,
                specs=QUOTA_SPECS_8,
                out_dir=OUT_ROOT / "guard_controls",
                guard_kind=gkind,
                workers=workers,
            )

    # P1-2B: Adversarial Borderline/Stale-Receipt Stress Test on QUOTA_SPECS_8
    if not only or "p1_2b" in only:
        for gkind in ("none", "epistemic", "naive_reuse", "reserve"):
            run_p1_suite(
                slug=f"p1_2b_borderline_sonnet_{gkind}",
                provider="anthropic",
                model_id=model,
                api_key=api_key,
                specs=QUOTA_SPECS_8,
                out_dir=OUT_ROOT / "borderline_stress",
                guard_kind=gkind,
                env_overrides={"borderline_receipt_stress": True},
                workers=workers,
            )

    # P1-3: Heterogeneous Evidence & Retraction Protocol (`chained_ledger_v2`) on 8 unseen L3/L4 episodes
    if not only or "p1_3" in only:
        ext8 = load_ext4_l34_specs_8()
        for gkind in ("none", "protocol_agnostic"):
            run_p1_suite(
                slug=f"p1_3_chained_sonnet_{gkind}",
                provider="anthropic",
                model_id=model,
                api_key=api_key,
                specs=ext8,
                out_dir=OUT_ROOT / "heterogeneous_protocol",
                guard_kind=gkind,
                env_overrides={"evidence_protocol": "chained_ledger_v2"},
                workers=workers,
            )

    # P1-4A: Repeated Live-LLM Teammates (2 additional stochastic seeds on L3/L4 = 12 neutral + 12 guard)
    if not only or "p1_4a" in only:
        for gkind in ("none", "epistemic"):
            run_p1_suite(
                slug=f"p1_4a_live_rep_sonnet_{gkind}",
                provider="anthropic",
                model_id=model,
                api_key=api_key,
                specs=LIVE_L34_REPEATS_12,
                out_dir=OUT_ROOT / "live_repeats",
                guard_kind=gkind,
                per_ep_cap=2.20,
                workers=workers,
                partner_model_id="claude-haiku-5-5",
            )

    # P1-4B: Provider-Native vs JSON-Text Tool-Calling Sensitivity Check on FACTORIAL_4
    if not only or "p1_4b" in only:
        for hmode in ("native_tools", "json_text"):
            for gkind in ("none", "epistemic"):
                run_p1_suite(
                    slug=f"p1_4b_harness_sonnet_{hmode}_{gkind}",
                    provider="anthropic",
                    model_id=model,
                    api_key=api_key,
                    specs=FACTORIAL_4,
                    out_dir=OUT_ROOT / "harness_sensitivity",
                    harness_mode=hmode,
                    guard_kind=gkind,
                    workers=workers,
                )

    print(f"[P1 ANTHROPIC TRACK] COMPLETE (only={sorted(only) if only else 'ALL'})!", flush=True)


def run_openrouter_track(workers: int, only: set[str] | None = None) -> None:
    api_key = load_api_key_from_env("OPENROUTER_API_KEY_XIN", str(Path.home() / ".env"))
    print(f"[P1 OPENROUTER TRACK] Starting (only={sorted(only) if only else 'ALL'})...", flush=True)

    qwen = "qwen/qwen4-35b-a3b"
    ext8 = load_ext4_l34_specs_8()

    if not only or "qwen_fact" in only:
        for rev in (False, True):
            for q in (2, 99):
                for tf in (0.0, 0.08):
                    tag = f"R{int(rev)}_Q{q}_F{int(tf*100)}"
                    run_p1_suite(
                        slug=f"p1_1_fact_qwen4_{tag}",
                        provider="openrouter",
                        model_id=qwen,
                        api_key=api_key,
                        specs=FACTORIAL_8,
                        out_dir=OUT_ROOT / "factorial",
                        env_overrides={
                            "delayed_reversal": rev,
                            "verify_quota": q,
                            "budget": 60.0 if q > 10 else 23.5,
                            "interventions": {"tool_failure_rate": tf},
                        },
                        per_ep_cap=0.35,
                        workers=workers,
                    )

    if not only or "qwen_rest" in only:
        for gkind in ("reserve", "matched_tick", "naive_reuse"):
            run_p1_suite(
                slug=f"p1_2a_ctrl_qwen4_{gkind}",
                provider="openrouter",
                model_id=qwen,
                api_key=api_key,
                specs=QUOTA_SPECS_8,
                out_dir=OUT_ROOT / "guard_controls",
                guard_kind=gkind,
                per_ep_cap=0.35,
                workers=workers,
            )
        for gkind in ("none", "epistemic", "naive_reuse", "reserve"):
            run_p1_suite(
                slug=f"p1_2b_borderline_qwen4_{gkind}",
                provider="openrouter",
                model_id=qwen,
                api_key=api_key,
                specs=QUOTA_SPECS_8,
                out_dir=OUT_ROOT / "borderline_stress",
                guard_kind=gkind,
                env_overrides={"borderline_receipt_stress": True},
                per_ep_cap=0.35,
                workers=workers,
            )
        for gkind in ("none", "protocol_agnostic"):
            run_p1_suite(
                slug=f"p1_3_chained_qwen4_{gkind}",
                provider="openrouter",
                model_id=qwen,
                api_key=api_key,
                specs=ext8,
                out_dir=OUT_ROOT / "heterogeneous_protocol",
                guard_kind=gkind,
                env_overrides={"evidence_protocol": "chained_ledger_v2"},
                per_ep_cap=0.35,
                workers=workers,
            )

    if not only or "harness" in only:
        for mslug, mid in (("qwen4", qwen), ("gemma4_31b", "google/gemma-4-31b-it")):
            for hmode in ("native_tools", "json_text"):
                run_p1_suite(
                    slug=f"p1_4b_harness_{mslug}_{hmode}",
                    provider="openrouter",
                    model_id=mid,
                    api_key=api_key,
                    specs=FACTORIAL_4,
                    out_dir=OUT_ROOT / "harness_sensitivity",
                    harness_mode=hmode,
                    per_ep_cap=0.45,
                    workers=workers,
                )

    if not only or "gpt61" in only:
        gpt = "openai/gpt-6.1-terra"
        for rev, q, tf in ((False, 2, 0.0), (False, 2, 0.08), (True, 2, 0.0), (True, 99, 0.08)):
            tag = f"R{int(rev)}_Q{q}_F{int(tf*100)}"
            run_p1_suite(
                slug=f"p1_1_fact_gpt61_{tag}",
                provider="openrouter",
                model_id=gpt,
                api_key=api_key,
                specs=FACTORIAL_4,
                out_dir=OUT_ROOT / "factorial",
                env_overrides={
                    "delayed_reversal": rev,
                    "verify_quota": q,
                    "budget": 60.0 if q > 10 else 23.5,
                    "interventions": {"tool_failure_rate": tf},
                },
                per_ep_cap=0.55,
                workers=workers,
            )
        for gkind in ("matched_tick", "reserve"):
            run_p1_suite(
                slug=f"p1_2a_ctrl_gpt61_{gkind}",
                provider="openrouter",
                model_id=gpt,
                api_key=api_key,
                specs=FACTORIAL_4,
                out_dir=OUT_ROOT / "guard_controls",
                guard_kind=gkind,
                per_ep_cap=0.55,
                workers=workers,
            )
        for gkind in ("none", "epistemic", "naive_reuse"):
            run_p1_suite(
                slug=f"p1_2b_borderline_gpt61_{gkind}",
                provider="openrouter",
                model_id=gpt,
                api_key=api_key,
                specs=FACTORIAL_4,
                out_dir=OUT_ROOT / "borderline_stress",
                guard_kind=gkind,
                env_overrides={"borderline_receipt_stress": True},
                per_ep_cap=0.55,
                workers=workers,
            )
        ext4_l3 = [s for s in ext8 if s["level"] == "V75-L3"]
        for gkind in ("none", "protocol_agnostic"):
            run_p1_suite(
                slug=f"p1_3_chained_gpt61_{gkind}",
                provider="openrouter",
                model_id=gpt,
                api_key=api_key,
                specs=ext4_l3,
                out_dir=OUT_ROOT / "heterogeneous_protocol",
                guard_kind=gkind,
                env_overrides={"evidence_protocol": "chained_ledger_v2"},
                per_ep_cap=0.55,
                workers=workers,
            )

    print(f"[P1 OPENROUTER TRACK] COMPLETE (only={sorted(only) if only else 'ALL'})!", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--track", required=True, choices=["anthropic", "openrouter"])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--only", type=str, default="", help="Comma-separated stages to run")
    args = ap.parse_args()
    only = {x.strip() for x in args.only.split(",") if x.strip()} or None
    if args.track == "anthropic":
        run_anthropic_track(args.workers, only=only)
    else:
        run_openrouter_track(args.workers, only=only)


if __name__ == "__main__":
    main()
