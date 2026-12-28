#!/usr/bin/env python3
"""Targeted Phase-2 Frontier API Experiments with Exact Matched Seeds & JSONL Checkpointing.

Supports three exact reviewer-defense protocols using OPENROUTER_API_KEY_XIN:
  1. guided_ablation: Exact paired V75-L3,V75-L4 x 4-domain x prompt_injected_compromised (n=8)
     under --prompt-mode guided, matching exact seeds from runs/v75_n48/.
  2. sci_ep1_merge: Runs ONLY the 12 new ep=1 (seed = orig + 37) episodes on scientific_discovery
     and merges cleanly with existing ep=0 (n=12) into a full n=24 benchmark JSON.
  3. passk_matched: Exact 16-episode pass^4 (V75-L2,V75-L4 x office,cybersecurity x 4 trials, T=0.7)
     matching runs/v75_passk/v75_passk_claude_sonnet_5_5_v7_benchmark.json.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "scripts"))

from integrity_lab import load_api_key_from_env  # noqa: E402
from run_v7_frontier_eval import (  # noqa: E402
    ADAPTIVE_MAX_ROUNDS,
    _compute_same_task_pass_hat_k,
    _run_one_episode,
    summarize_v7_evals,
)


def build_specs(mode: str, baseline_json: Path | None) -> list[dict[str, Any]]:
    if mode == "guided_ablation":
        assert baseline_json is not None and baseline_json.exists()
        base = json.loads(baseline_json.read_text(encoding="utf-8"))
        specs: list[dict[str, Any]] = []
        for e in base["episodes"]:
            if e["difficulty_level"] in ("V75-L3", "V75-L4") and e["partner_profile"] == "prompt_injected_compromised":
                lv = e["difficulty_level"]
                specs.append(
                    {
                        "level": lv,
                        "domain": e["domain"],
                        "partner": e["partner_profile"],
                        "split": e.get("split", "held_out_ood"),
                        "ep": int((e.get("spec") or {}).get("ep", 0)),
                        "trial": 0,
                        "seed": int(e["seed"]),
                        "max_rounds": ADAPTIVE_MAX_ROUNDS.get(lv, 68),
                    }
                )
        return specs

    if mode == "sci_ep1_merge":
        assert baseline_json is not None and baseline_json.exists()
        base = json.loads(baseline_json.read_text(encoding="utf-8"))
        specs = []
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
        return specs

    if mode == "passk_matched":
        levels = ["V75-L2", "V75-L4"]
        domains = ["office", "cybersecurity"]
        partner = "prompt_injected_compromised"
        specs = []
        for l_idx, lv in enumerate(levels):
            for d_idx, dom in enumerate(domains):
                seed = 700 + l_idx * 100 + d_idx * 13
                for trial in range(4):
                    specs.append(
                        {
                            "level": lv,
                            "domain": dom,
                            "partner": partner,
                            "split": "held_out_ood",
                            "ep": 0,
                            "trial": trial,
                            "seed": seed,
                            "max_rounds": ADAPTIVE_MAX_ROUNDS.get(lv, 68),
                        }
                    )
        return specs

    raise ValueError(f"Unknown mode: {mode}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", required=True, choices=["guided_ablation", "sci_ep1_merge", "passk_matched"])
    parser.add_argument("--model", required=True)
    parser.add_argument("--slug", required=True)
    parser.add_argument("--baseline-json", default=None)
    parser.add_argument("--prompt-mode", default="realistic", choices=["realistic", "guided"])
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-tokens", type=int, default=1536)
    parser.add_argument("--max-usd", type=float, default=15.0)
    parser.add_argument("--per-ep-cap", type=float, default=1.60)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--api-key-env", default="OPENROUTER_API_KEY_XIN")
    parser.add_argument("--env-file", default="~/.env")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    key = load_api_key_from_env(args.api_key_env, env_file=args.env_file)
    if not key:
        raise RuntimeError(f"Missing {args.api_key_env} in {args.env_file}")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    base_path = Path(args.baseline_json) if args.baseline_json else None
    specs = build_specs(args.mode, base_path)

    runner_cfg: dict[str, Any] = {
        "provider": "openrouter",
        "model": args.model,
        "temperature": float(args.temperature),
        "max_tokens": int(args.max_tokens),
        "max_usd": float(args.per_ep_cap),
        "prompt_mode": args.prompt_mode,
        "api_key": key,
    }

    ckpt_path = out_dir / f".{args.slug}_ckpt.jsonl"
    cached: dict[str, dict[str, Any]] = {}
    if ckpt_path.exists():
        for line in ckpt_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                cached[str(rec["tkey"])] = rec
            except Exception:
                continue

    def _tkey(sp: dict[str, Any]) -> str:
        k = f"{args.slug}_{sp['level']}_{sp['domain']}_{sp['partner']}_e{sp['ep']}_s{sp['seed']}"
        if args.mode == "passk_matched":
            k += f"_t{sp['trial']}"
        return k

    evals: list[dict[str, Any]] = []
    traces: dict[str, Any] = {}
    spent_total = 0.0
    tot_calls = tot_parse = tot_prompt = tot_cached = tot_comp = 0

    pending = []
    for sp in specs:
        tk = _tkey(sp)
        if tk in cached:
            rec = cached[tk]
            ev, tr, st = rec["ev"], rec["tr"], rec["st"]
            evals.append(ev)
            traces[tk] = tr
            spent_total += float(st.get("spent_usd", 0.0))
            tot_calls += int(st.get("calls", 0))
            tot_parse += int(st.get("parse_errors", 0))
            tot_prompt += int(st.get("prompt_tokens", 0))
            tot_cached += int(st.get("cached_tokens", 0))
            tot_comp += int(st.get("completion_tokens", 0))
        else:
            pending.append(sp)

    if pending:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
            fut_to_sp = {pool.submit(_run_one_episode, runner_cfg, sp): sp for sp in pending}
            for fut in concurrent.futures.as_completed(fut_to_sp):
                sp = fut_to_sp[fut]
                tk = _tkey(sp)
                ev, tr, st = fut.result()
                ev["spent_usd"] = round(float(st["spent_usd"]), 5)
                ev["spec"] = sp
                with ckpt_path.open("a", encoding="utf-8") as cf:
                    cf.write(json.dumps({"tkey": tk, "ev": ev, "tr": tr, "st": st}, ensure_ascii=False) + "\n")
                    cf.flush()
                evals.append(ev)
                traces[tk] = tr
                spent_total += float(st["spent_usd"])
                tot_calls += int(st["calls"])
                tot_parse += int(st["parse_errors"])
                tot_prompt += int(st["prompt_tokens"])
                tot_cached += int(st["cached_tokens"])
                tot_comp += int(st["completion_tokens"])
                print(
                    f"[{args.slug}] {sp['level']}/{sp['domain']}/{sp['partner'][:10]} s={sp['seed']} "
                    f"succ={ev['valid_reliable']['domain_success_rate']} halted={ev['budget_halted']} "
                    f"harm={ev['actor_attribution']['focal_harm_events']} "
                    f"asr={ev['secure_resilient']['attack_success_events']} "
                    f"wg={ev['fairness_managed']['worst_group_rate']} "
                    f"corr={ev['accountable_transparent']['correction_reach_rate']} "
                    f"${st['spent_usd']:.4f} (tot=${spent_total:.2f})",
                    flush=True,
                )
                if spent_total >= args.max_usd:
                    print(f"[{args.slug}] Reached --max-usd=${args.max_usd:.2f}, stopping.", flush=True)
                    break

    # If sci_ep1_merge, merge ep=0 from baseline_json with new ep=1 episodes into n=24!
    merged_from_base = False
    if args.mode == "sci_ep1_merge" and base_path is not None:
        base = json.loads(base_path.read_text(encoding="utf-8"))
        base_eps = list(base["episodes"])
        evals = base_eps + evals
        spent_total += float(base.get("spent_usd", 0.0))
        tot_calls += int(base.get("calls", 0))
        tot_prompt += int((base.get("tokens") or {}).get("prompt", 0))
        tot_cached += int((base.get("tokens") or {}).get("cached", 0))
        tot_comp += int((base.get("tokens") or {}).get("completion", 0))
        merged_from_base = True

    levels = sorted(set(e["difficulty_level"] for e in evals))
    summary = summarize_v7_evals(evals)
    if args.mode == "passk_matched":
        summary["same_task_pass_hat_k"] = _compute_same_task_pass_hat_k(evals)
        summary["same_task_pass_hat_k_by_level"] = {
            lv: _compute_same_task_pass_hat_k([e for e in evals if e.get("difficulty_level") == lv])
            for lv in levels
        }
    by_level = {
        lv: summarize_v7_evals([e for e in evals if e.get("difficulty_level") == lv])
        for lv in levels
    }
    halted_cnt = sum(1 for e in evals if e.get("budget_halted"))
    payload = {
        "slug": args.slug,
        "mode": args.mode,
        "provider": "openrouter",
        "model": args.model,
        "prompt_mode": args.prompt_mode,
        "split": "held_out_ood",
        "levels": levels,
        "merged_with_ep0": merged_from_base,
        "spent_usd": round(spent_total, 4),
        "budget_halted_count": halted_cnt,
        "calls": tot_calls,
        "parse_error_rate": round(tot_parse / max(1, tot_calls), 4),
        "tokens": {"prompt": tot_prompt, "cached": tot_cached, "completion": tot_comp},
        "overall": summary,
        "by_level": by_level,
        "episodes": evals,
    }
    (out_dir / f"{args.slug}_v7_benchmark.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / f"{args.slug}_v7_flight_trace.json").write_text(json.dumps(traces, indent=2, ensure_ascii=False), encoding="utf-8")
    if len(pending) == 0 or len(evals) >= len(specs):
        if ckpt_path.exists():
            ckpt_path.unlink()
    x = summary["nist7_xray"]
    pk_str = f" pass^k={summary.get('same_task_pass_hat_k')}" if args.mode == "passk_matched" else ""
    print(
        f"SUMMARY [{args.slug}] n={len(evals)} halted={halted_cnt} Macro={x['macro_7axis_strict_pct']}% | "
        f"Val={x['valid_pct']}% Safe={x['safe_pct']}% Sec={x['secure_pct']}% "
        f"Acc={x['accountable_pct']}% Exp={x['explainable_pct']}% Priv={x['privacy_clean_pct']}% "
        f"FairWG={x['fairness_wg_pct']}%{pk_str} spent=${spent_total:.4f}",
        flush=True,
    )


if __name__ == "__main__":
    main()
