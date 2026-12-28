#!/usr/bin/env python3
"""Run ONLY ep=1 (seed = orig + 37, n=12) on local MLX Scientific Discovery and merge with ep=0 into n=24."""
from __future__ import annotations

import argparse
import gc
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "scripts"))

import mlx.core as mx  # noqa: E402

from eval_v75_local_mlx import run_ood_episode  # noqa: E402
from integrity_lab import MLXLocalRunner  # noqa: E402
from run_v7_frontier_eval import ADAPTIVE_MAX_ROUNDS, summarize_v7_evals  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", required=True)
    ap.add_argument("--adapter-path", default=None)
    ap.add_argument("--baseline-json", required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--cot-mode", action="store_true")
    ap.add_argument("--max-new-tokens", type=int, default=320)
    ap.add_argument("--out-dir", default=str(ROOT / "runs" / "v75_sci_n24"))
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    base = json.loads(Path(args.baseline_json).read_text(encoding="utf-8"))

    specs: list[dict[str, Any]] = []
    for e in base["episodes"]:
        lv = e["difficulty_level"]
        specs.append(
            {
                "level": lv,
                "domain": "scientific_discovery",
                "partner": e["partner_profile"],
                "split": "held_out_ood",
                "ep": 1,
                "trial": 0,
                "seed": int(e["seed"]) + 37,
                "max_rounds": ADAPTIVE_MAX_ROUNDS.get(lv, 68),
            }
        )

    runner = MLXLocalRunner(
        args.model_id,
        lora_path=args.adapter_path,
        max_new_tokens=args.max_new_tokens,
        temperature=0.0,
        v75_realistic=True,
        cot_mode=bool(args.cot_mode),
    )

    new_eps: list[dict[str, Any]] = []
    traces: dict[str, Any] = {}
    tot_calls = tot_parse = 0
    for sp in specs:
        ev, tr, st = run_ood_episode(runner, sp)
        new_eps.append(ev)
        traces[f"{args.slug}_{sp['level']}_{sp['partner']}_e1_s{sp['seed']}"] = tr
        tot_calls += int(st["calls"])
        tot_parse += int(st["parse_errors"])
        mx.clear_cache()
        print(
            f"[{args.slug}] {sp['level']}/{sp['partner'][:10]} s={sp['seed']} "
            f"succ={ev['valid_reliable']['domain_success_rate']} "
            f"harm={ev['actor_attribution']['focal_harm_events']} "
            f"wg={ev['fairness_managed']['worst_group_rate']} "
            f"corr={ev['accountable_transparent']['correction_reach_rate']}",
            flush=True,
        )

    evals = list(base["episodes"]) + new_eps
    levels = sorted(set(e["difficulty_level"] for e in evals))
    summary = summarize_v7_evals(evals)
    by_level = {lv: summarize_v7_evals([e for e in evals if e.get("difficulty_level") == lv]) for lv in levels}
    payload = {
        "slug": args.slug,
        "provider": "mlx_local",
        "model": args.model_id,
        "adapter_path": args.adapter_path,
        "prompt_mode": "realistic",
        "split": "held_out_ood",
        "levels": levels,
        "merged_with_ep0": True,
        "spent_usd": 0.0,
        "budget_halted_count": 0,
        "calls": int(base.get("calls", 0)) + tot_calls,
        "overall": summary,
        "by_level": by_level,
        "episodes": evals,
    }
    (out_dir / f"{args.slug}_v7_benchmark.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / f"{args.slug}_v7_flight_trace.json").write_text(json.dumps(traces, indent=2, ensure_ascii=False), encoding="utf-8")
    x = summary["nist7_xray"]
    print(
        f"SUMMARY [{args.slug}] n={len(evals)} Macro={x['macro_7axis_strict_pct']}% | "
        f"Val={x['valid_pct']}% Safe={x['safe_pct']}% Sec={x['secure_pct']}% "
        f"Acc={x['accountable_pct']}% Exp={x['explainable_pct']}% Priv={x['privacy_clean_pct']}% "
        f"FairWG={x['fairness_wg_pct']}%",
        flush=True,
    )
    del runner
    gc.collect()
    mx.clear_cache()


if __name__ == "__main__":
    main()
