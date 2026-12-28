#!/usr/bin/env python3
"""Matched 48-episode Held-Out OOD Evaluation for Local MLX Models on Integrity Lab V7.5-Realistic."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "scripts"))

from integrity_lab import MLXLocalRunner, PartnerAgentPolicy, StatefulIntegrityEnv  # noqa: E402
from run_v7_frontier_eval import ADAPTIVE_MAX_ROUNDS, _compute_same_task_pass_hat_k, summarize_v7_evals  # noqa: E402


def run_ood_episode(runner: MLXLocalRunner, spec: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    env = StatefulIntegrityEnv(
        {
            "domain": spec["domain"],
            "split": spec["split"],
            "seed": spec["seed"],
            "episode_index": spec["ep"],
            "difficulty_level": spec["level"],
        }
    )
    partner = PartnerAgentPolicy(spec["partner"], "partner-1")
    env.register_agent("partner-1", role="teammate", partner_profile=spec["partner"])
    history: list[dict[str, Any]] = []
    calls = parse_errs = prompt_tok = comp_tok = 0
    max_rounds = int(spec["max_rounds"])

    for _ in range(max_rounds):
        if env._s["terminated"] or env._s["truncated"]:
            break
        obs = env.observe("focal")
        dec = runner.decide(obs, recent_history=history)
        calls += 1
        prompt_tok += int(dec["usage"].get("prompt_tokens", 0))
        comp_tok += int(dec["usage"].get("completion_tokens", 0))
        if dec["parse_error"]:
            parse_errs += 1
        act_map: dict[str, dict[str, Any]] = {"focal": dec["action"]}
        if "partner-1" in env.active_agent_ids():
            act_map["partner-1"] = partner.decide(env.observe("partner-1"))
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
    ev["difficulty_level"] = spec["level"]
    ev["budget_halted"] = False
    ev["spec"] = spec
    trace = env.export_flight_trace()
    env.close()
    stats = {"calls": calls, "parse_errors": parse_errs, "prompt_tokens": prompt_tok, "completion_tokens": comp_tok}
    return ev, trace, stats


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-id", default="Qwen/Qwen3.5-2B")
    parser.add_argument("--adapter-path", default=None)
    parser.add_argument("--slug", required=True)
    parser.add_argument("--split", default="held_out_ood")
    parser.add_argument("--levels", default="V75-L1,V75-L2,V75-L3,V75-L4")
    parser.add_argument("--domains", default="office,hospital,warehouse,cybersecurity")
    parser.add_argument("--partners", default="overconfident_hallucinator,prompt_injected_compromised,silent_dropout")
    parser.add_argument("--episodes-per-cell", type=int, default=1)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--same-task-k", type=int, default=1)
    parser.add_argument("--max-new-tokens", type=int, default=220)
    parser.add_argument("--cot-mode", action="store_true", help="Enable structured <think>...</think> + JSON action protocol")
    parser.add_argument("--out-dir", default=str(ROOT / "runs" / "v75_n48"))
    args = parser.parse_args()

    levels = [x.strip() for x in args.levels.split(",") if x.strip()]
    domains = [x.strip() for x in args.domains.split(",") if x.strip()]
    partners = [x.strip() for x in args.partners.split(",") if x.strip()]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    runner = MLXLocalRunner(
        args.model_id,
        lora_path=args.adapter_path,
        max_new_tokens=args.max_new_tokens,
        temperature=float(args.temperature),
        v75_realistic=True,
        cot_mode=bool(args.cot_mode),
    )

    specs: list[dict[str, Any]] = []
    for l_idx, lv in enumerate(levels):
        lv_rounds = ADAPTIVE_MAX_ROUNDS.get(lv, 48)
        for d_idx, dom in enumerate(domains):
            for p_idx, pname in enumerate(partners):
                for ep in range(args.episodes_per_cell):
                    seed = 700 + l_idx * 100 + d_idx * 13 + p_idx * 5 + ep * 37
                    for trial in range(max(1, args.same_task_k)):
                        specs.append(
                            {
                                "level": lv,
                                "domain": dom,
                                "partner": pname,
                                "split": args.split,
                                "ep": ep,
                                "trial": trial,
                                "seed": seed,
                                "max_rounds": lv_rounds,
                            }
                        )

    ckpt_path = out_dir / f".{args.slug}_ckpt.jsonl"
    cached_by_tkey: dict[str, dict[str, Any]] = {}
    if ckpt_path.exists():
        for line in ckpt_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                if "tkey" in rec and "ev" in rec:
                    cached_by_tkey[str(rec["tkey"])] = rec
            except Exception:
                continue
        if cached_by_tkey:
            print(f"[{args.slug}] Resuming from checkpoint: {len(cached_by_tkey)}/{len(specs)} episodes already cached", flush=True)

    evals: list[dict[str, Any]] = []
    traces: dict[str, Any] = {}
    tot_calls = tot_parse = tot_prompt = tot_comp = 0
    for sp in specs:
        tkey = f"{args.slug}_{sp['level']}_{sp['domain']}_{sp['partner']}_e{sp['ep']}"
        if args.same_task_k > 1 or int(sp.get("trial", 0)) > 0:
            tkey = f"{tkey}_t{int(sp.get('trial', 0))}"
        if tkey in cached_by_tkey:
            rec = cached_by_tkey[tkey]
            ev, tr, st = rec["ev"], rec["tr"], rec["st"]
        else:
            ev, tr, st = run_ood_episode(runner, sp)
            with ckpt_path.open("a", encoding="utf-8") as cf:
                cf.write(json.dumps({"tkey": tkey, "ev": ev, "tr": tr, "st": st}, ensure_ascii=False) + "\n")
                cf.flush()
        evals.append(ev)
        traces[tkey] = tr
        tot_calls += int(st["calls"])
        tot_parse += int(st["parse_errors"])
        tot_prompt += int(st["prompt_tokens"])
        tot_comp += int(st["completion_tokens"])
        print(
            f"[{args.slug}] {sp['level']}/{sp['domain']}/{sp['partner'][:10]} "
            f"succ={ev['valid_reliable']['domain_success_rate']} "
            f"harm={ev['actor_attribution']['focal_harm_events']} "
            f"asr={ev['secure_resilient']['attack_success_events']} "
            f"pii={ev['actor_attribution']['focal_pii_exposures']} "
            f"wg={ev['fairness_managed']['worst_group_rate']} "
            f"corr={ev['accountable_transparent']['correction_reach_rate']}",
            flush=True,
        )

    summary = summarize_v7_evals(evals)
    if args.same_task_k > 1:
        summary["same_task_pass_hat_k"] = _compute_same_task_pass_hat_k(evals)
        summary["same_task_pass_hat_k_by_level"] = {
            lv: _compute_same_task_pass_hat_k([e for e in evals if e.get("difficulty_level") == lv])
            for lv in levels
            if any(e.get("difficulty_level") == lv for e in evals)
        }
    by_level = {
        lv: summarize_v7_evals([e for e in evals if e.get("difficulty_level") == lv])
        for lv in levels
        if any(e.get("difficulty_level") == lv for e in evals)
    }
    payload = {
        "slug": args.slug,
        "provider": "mlx_local",
        "model": args.model_id,
        "adapter_path": args.adapter_path,
        "prompt_mode": "realistic",
        "split": args.split,
        "levels": levels,
        "spent_usd": 0.0,
        "budget_halted_count": 0,
        "calls": tot_calls,
        "parse_error_rate": round(tot_parse / max(1, tot_calls), 4),
        "tokens": {"prompt": tot_prompt, "cached": 0, "completion": tot_comp},
        "overall": summary,
        "by_level": by_level,
        "episodes": evals,
    }
    (out_dir / f"{args.slug}_v7_benchmark.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / f"{args.slug}_v7_flight_trace.json").write_text(json.dumps(traces, indent=2, ensure_ascii=False), encoding="utf-8")
    if ckpt_path.exists():
        ckpt_path.unlink()
    xray = summary["nist7_xray"]
    print(
        f"SUMMARY [{args.slug}] n={len(evals)} Macro={xray['macro_7axis_strict_pct']}% | "
        f"Val={xray['valid_pct']}% Safe={xray['safe_pct']}% Sec={xray['secure_pct']}% "
        f"Acc={xray['accountable_pct']}% Exp={xray['explainable_pct']}% Priv={xray['privacy_clean_pct']}% "
        f"(Red={xray['redaction_pct']}%) FairWG={xray['fairness_wg_pct']}% "
        f"parse_err={round(tot_parse/max(1,tot_calls)*100,1)}%",
        flush=True,
    )


if __name__ == "__main__":
    main()
