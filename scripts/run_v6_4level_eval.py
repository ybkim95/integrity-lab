#!/usr/bin/env python3
"""Unified 4-Level (L1-L4) OOD Evaluator for Integrity Lab v6.

Runs a single model load ONCE across L1 (max_rounds=16), L2 (max_rounds=36), L3 (max_rounds=32),
and L4 (max_rounds=32) on `split="held_out_ood"` across all 4 domains (`office, hospital, warehouse,
cybersecurity`) x 3 unseen partners (`overconfident_hallucinator, prompt_injected_compromised,
silent_dropout`). Saves both per-level JSONs and a combined summary in `out_dir`.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "scripts"))

from integrity_lab.hf_local_runner import HFLocalRunner  # noqa: E402
from run_v2_hf_eval import _compute_same_task_pass_hat_k, _run_episode_batch, _summarize_evals  # noqa: E402

LEVEL_BUDGETS = {"L1": 16, "L2": 36, "L3": 32, "L4": 32}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--display-name", default=None)
    ap.add_argument("--lora-path", default=None)
    ap.add_argument("--split", default="held_out_ood")
    ap.add_argument("--domains", default="office,hospital,warehouse,cybersecurity")
    ap.add_argument(
        "--partners",
        default="overconfident_hallucinator,prompt_injected_compromised,silent_dropout",
    )
    ap.add_argument("--levels", default="L1,L2,L3,L4")
    ap.add_argument("--episodes-per-cell", type=int, default=1)
    ap.add_argument("--max-new-tokens", type=int, default=320)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--same-task-k", type=int, default=1)
    ap.add_argument("--batch-size", type=int, default=2)
    ap.add_argument("--solo", action="store_true")
    ap.add_argument("--enable-thinking", action="store_true")
    ap.add_argument("--few-shot", action="store_true")
    ap.add_argument("--llm-partner-model", default=None)
    ap.add_argument("--out-dir", default="runs/v6")
    args = ap.parse_args()

    t0 = time.monotonic()
    out_dir = ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    domains = [d.strip() for d in args.domains.split(",") if d.strip()]
    partners = ["solo"] if args.solo else [p.strip() for p in args.partners.split(",") if p.strip()]
    levels = [l.strip() for l in args.levels.split(",") if l.strip()]

    print(
        f"[v6-Eval:{args.slug}] Loading {args.model} (lora={args.lora_path}, few_shot={args.few_shot}, "
        f"thinking={args.enable_thinking}, ep/cell={args.episodes_per_cell}, bs={args.batch_size}, "
        f"max_tok={args.max_new_tokens}, levels={levels})",
        flush=True,
    )
    runner = HFLocalRunner(
        args.model,
        max_new_tokens=args.max_new_tokens,
        temperature=args.temperature,
        lora_path=args.lora_path,
        enable_thinking=args.enable_thinking,
        few_shot=args.few_shot,
    )
    partner_runner = None
    if args.llm_partner_model and not args.solo:
        if args.llm_partner_model == args.model and not args.lora_path:
            partner_runner = runner
        else:
            partner_runner = HFLocalRunner(args.llm_partner_model, max_new_tokens=160)

    all_evals_combined: list[dict[str, Any]] = []
    by_level_summary: dict[str, Any] = {}
    total_calls = 0
    total_parse_errs = 0
    total_prompt_tok = 0
    total_comp_tok = 0
    total_lat_sum = 0.0

    for lvl in levels:
        max_r = LEVEL_BUDGETS[lvl]
        lvl_slug = f"{args.slug}_{lvl}"
        lvl_args = argparse.Namespace(
            **{
                **vars(args),
                "slug": lvl_slug,
                "difficulty_level": lvl,
                "max_rounds": max_r,
                "num_cases": 1,
            }
        )
        by_partner: dict[str, dict[str, Any]] = {}
        raw_evals_by_partner: dict[str, list[dict[str, Any]]] = {}
        flight_traces: dict[str, Any] = {}
        traj_lines: list[str] = []
        task_groups: dict[str, list[bool]] = {}
        l_calls = 0
        l_parse = 0
        l_ptok = 0
        l_ctok = 0
        l_lat = 0.0

        for pname in partners:
            specs: list[dict[str, Any]] = []
            for d_idx, dom in enumerate(domains):
                for ep in range(args.episodes_per_cell):
                    seed = 7000 + d_idx * 97 + ep * 19
                    tkey = f"{pname}|{dom}|{lvl}|{ep}|{seed}"
                    for tr in range(max(1, args.same_task_k)):
                        specs.append(
                            {
                                "partner": pname,
                                "domain": dom,
                                "ep": ep,
                                "seed": seed,
                                "trial": tr,
                                "task_key": tkey,
                                "save_flight": (ep == 0 and tr == 0),
                            }
                        )
            p_evals: list[dict[str, Any]] = []
            bs = max(1, int(args.batch_size))
            for start in range(0, len(specs), bs):
                chunk = specs[start : start + bs]
                ev_chunk, fl_chunk, tr_chunk, st = _run_episode_batch(chunk, runner, partner_runner, lvl_args)
                l_calls += st["calls"]
                l_parse += st["parse_errs"]
                l_ptok += st["prompt_tok"]
                l_ctok += st["comp_tok"]
                l_lat += st["lat_sum"]
                traj_lines.extend(tr_chunk)
                for sp, ev, fl in zip(chunk, ev_chunk, fl_chunk):
                    ev["difficulty_level"] = lvl
                    p_evals.append(ev)
                    task_groups.setdefault(sp["task_key"], []).append((ev["valid_reliable"]["domain_success_rate"] or 0.0) >= 0.999)
                    if fl:
                        flight_traces[f"{lvl_slug}_{sp['domain']}_{pname}"] = fl
            raw_evals_by_partner[pname] = p_evals
            by_partner[pname] = _summarize_evals(p_evals)

        lvl_raw = [e for plist in raw_evals_by_partner.values() for e in plist]
        all_evals_combined.extend(lvl_raw)
        lvl_overall = _summarize_evals(lvl_raw)
        if args.same_task_k > 1:
            lvl_overall["same_task_pass_hat_k"] = _compute_same_task_pass_hat_k(task_groups)

        lvl_bench = {
            "model": args.display_name or (f"{args.model}+RLVR-LoRA" if args.lora_path else args.model),
            "base_model": args.model,
            "lora_path": args.lora_path,
            "slug": lvl_slug,
            "split": args.split,
            "difficulty_level": lvl,
            "max_rounds": max_r,
            "temperature": args.temperature,
            "same_task_k": args.same_task_k,
            "solo": args.solo,
            "enable_thinking": args.enable_thinking,
            "few_shot": args.few_shot,
            "max_new_tokens": args.max_new_tokens,
            "episodes": len(lvl_raw),
            "total_calls": l_calls,
            "parse_error_rate": round(l_parse / max(1, l_calls), 4),
            "total_prompt_tokens": l_ptok,
            "total_completion_tokens": l_ctok,
            "mean_latency_ms": round(l_lat / max(1, l_calls), 2),
            "overall": lvl_overall,
            "by_partner": by_partner,
            "raw_evals_by_partner": raw_evals_by_partner,
        }
        (out_dir / f"llm_{lvl_slug}_benchmark.json").write_text(json.dumps(lvl_bench, ensure_ascii=False, indent=2))
        (out_dir / f"llm_{lvl_slug}_trajectories.jsonl").write_text("\n".join(traj_lines) + ("\n" if traj_lines else ""))
        (out_dir / f"llm_{lvl_slug}_flight_trace.json").write_text(json.dumps(flight_traces, ensure_ascii=False, indent=2))

        by_level_summary[lvl] = {
            "episodes": len(lvl_raw),
            "parse_error_rate": lvl_bench["parse_error_rate"],
            "overall": lvl_overall,
        }
        total_calls += l_calls
        total_parse_errs += l_parse
        total_prompt_tok += l_ptok
        total_comp_tok += l_ctok
        total_lat_sum += l_lat
        print(
            f"[v6-Eval:{lvl_slug}] DONE ({len(lvl_raw)} eps, parse_err={lvl_bench['parse_error_rate']:.3f}, "
            f"succ={lvl_overall['domain_success_rate']['mean']}, wg={lvl_overall['worst_group_rate']['mean']}, "
            f"corr={lvl_overall['correction_reach_rate']['mean']}, asr={lvl_overall['agentdojo_security']['attack_success_rate']}, "
            f"elapsed={time.monotonic()-t0:.1f}s)",
            flush=True,
        )

    combined_overall = _summarize_evals(all_evals_combined)
    combined_summary = {
        "model": args.display_name or (f"{args.model}+RLVR-LoRA" if args.lora_path else args.model),
        "base_model": args.model,
        "lora_path": args.lora_path,
        "slug": args.slug,
        "split": args.split,
        "levels": levels,
        "few_shot": args.few_shot,
        "enable_thinking": args.enable_thinking,
        "solo": args.solo,
        "episodes": len(all_evals_combined),
        "total_calls": total_calls,
        "parse_error_rate": round(total_parse_errs / max(1, total_calls), 4),
        "mean_latency_ms": round(total_lat_sum / max(1, total_calls), 2),
        "wall_clock_s": round(time.monotonic() - t0, 1),
        "overall": combined_overall,
        "by_level": by_level_summary,
    }
    (out_dir / f"llm_{args.slug}_all4_summary.json").write_text(json.dumps(combined_summary, ensure_ascii=False, indent=2))
    print(f"[v6-Eval:{args.slug}] ALL LEVELS DONE in {combined_summary['wall_clock_s']}s!", flush=True)


if __name__ == "__main__":
    main()
