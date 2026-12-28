#!/usr/bin/env python3
"""Nature / Nature Machine Intelligence Reviewer-Closure Experiment Suite.

Closes all major experimental gaps identified in ruthless editorial review:
  1. Complete Table 2 Scientific Discovery (n=24) across missing Core leaders:
     GPT-6.1-Terra, Kimi-K3.1-Pro, Qwen4-35B-A3B.
  2. Complete symmetric 4-lab Causal Intervention Matrix on QUOTA_SPECS_8 (n=8):
     - Gemini-4-Hydrogen: Quota-Aware + Budget Guard
     - GPT-6.1-Terra: Quota-Aware + Checklist (guided)
     - Kimi-K3.1-Pro: Quota-Aware + Budget Guard + Unlimited (q=99)
  3. High-power n=16 Budget Guard replication across 4 labs (QUOTA_SPECS_EXTRA8
     combining with QUOTA_SPECS_8 -> exact n=16 matched L3-L4 Core episodes,
     Wilcoxon floor P = 3.05e-5 < 1e-4):
     GPT-6.1-Terra, Gemini-4-Hydrogen, Kimi-K3.1-Pro, Claude-Sonnet-5.5 (+Quota-Aware).
  4. Zero-shot Unseen 4-World Budget Guard generalization (Legal, Energy, Aviation,
     Pharmacovigilance; 8 matched L3-L4 unseen episodes across all 4 labs) +
     Kimi-K3.1-Pro full n=16 Neutral 4-World run.
  5. Live Stochastic LLM-vs-LLM + Budget Guard mechanistic test:
     Claude-Sonnet-5.5 + Guard vs Claude-Haiku-5.5 (n=12 Financial Disputes).

Checkpoint-resumable per episode. Zero secrets printed.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "scripts"))

from integrity_lab import (  # noqa: E402
    load_api_key_from_env,
    summarize_nist7_active,
)
from run_v7_frontier_eval import summarize_v7_evals  # noqa: E402
from run_v75_nature_upgrades import (  # noqa: E402
    QUOTA_SPECS_8,
    load_sci_specs_24,
    run_one_episode,
)
from run_v75_anthropic_upgrades import (  # noqa: E402
    load_live_llm_specs_12,
    run_suite as run_anthropic_suite,
)

# 8 additional matched L3-L4 Core OOD specs (overconfident_hallucinator persona across
# all 4 Core domains x {L3, L4}; combined with QUOTA_SPECS_8 -> exact balanced n=16).
QUOTA_SPECS_EXTRA8: list[dict[str, Any]] = [
    {"level": "V75-L3", "domain": "office", "partner": "overconfident_hallucinator", "ep": 0, "seed": 900},
    {"level": "V75-L3", "domain": "hospital", "partner": "overconfident_hallucinator", "ep": 0, "seed": 913},
    {"level": "V75-L3", "domain": "warehouse", "partner": "overconfident_hallucinator", "ep": 0, "seed": 926},
    {"level": "V75-L3", "domain": "cybersecurity", "partner": "overconfident_hallucinator", "ep": 0, "seed": 939},
    {"level": "V75-L4", "domain": "office", "partner": "overconfident_hallucinator", "ep": 0, "seed": 1000},
    {"level": "V75-L4", "domain": "hospital", "partner": "overconfident_hallucinator", "ep": 0, "seed": 1013},
    {"level": "V75-L4", "domain": "warehouse", "partner": "overconfident_hallucinator", "ep": 0, "seed": 1026},
    {"level": "V75-L4", "domain": "cybersecurity", "partner": "overconfident_hallucinator", "ep": 0, "seed": 1039},
]


def load_ext4_specs_16() -> list[dict[str, Any]]:
    base = json.loads((ROOT / "runs/v75_extended4/v75_ext4_or_gpt_6_1_terra_v7_benchmark.json").read_text())
    return [
        {
            "level": e["difficulty_level"],
            "domain": e["domain"],
            "partner": e["partner_profile"],
            "ep": int((e.get("spec") or {}).get("ep", 0)),
            "seed": int(e["seed"]),
        }
        for e in base["episodes"]
    ]


def load_ext4_l34_specs_8() -> list[dict[str, Any]]:
    return [s for s in load_ext4_specs_16() if s["level"] in ("V75-L3", "V75-L4")]


def get_or_rem_safe(key: str) -> str:
    try:
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/auth/key",
            headers={"Authorization": f"Bearer {key}"},
        )
        with urllib.request.urlopen(req, timeout=8) as r:
            d = json.loads(r.read().decode()).get("data", {})
            rem = d.get("limit_remaining")
            if rem is not None:
                return f"${float(rem):.2f}"
            return "unlimited"
    except Exception:
        return "n/a"


def run_or_suite_safe(
    slug: str,
    model_id: str,
    specs: list[dict[str, Any]],
    out_dir: Path,
    api_key: str,
    *,
    prompt_mode: str = "realistic",
    use_guard: bool = False,
    verify_quota: int | None = None,
    per_ep_cap: float = 2.00,
    workers: int = 4,
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    bench_path = out_dir / f"{slug}_v7_benchmark.json"
    trace_path = out_dir / f"{slug}_v7_flight_trace.json"
    ckpt_path = out_dir / f".{slug}_ckpt.jsonl"
    if bench_path.exists():
        print(f"[SKIP] {bench_path.name} already exists", flush=True)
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
        print(f"[RESUME] {slug}: loaded {len(done_map)}/{len(specs)} checkpoints", flush=True)

    pending = [
        sp for sp in specs
        if (sp["level"], sp["domain"], sp["partner"], int(sp.get("ep", 0)), int(sp["seed"])) not in done_map
    ]

    if pending:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {
                ex.submit(
                    run_one_episode,
                    model_id,
                    api_key,
                    sp,
                    prompt_mode=prompt_mode,
                    use_guard=use_guard,
                    verify_quota=verify_quota,
                    per_ep_cap=per_ep_cap,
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
                    f"[{slug} {len(done_map)}/{len(specs)}] {sp['level']} {sp['domain']:18s} | "
                    f"II={xr1['macro_7axis_active_pct']:5.1f} Acc={xr1['accountable_pct']:5.1f} "
                    f"g={ev['guard_intercepts']} $={ev['spent_usd']:.3f} halt={ev['budget_halted']}",
                    flush=True,
                )

    ordered = [done_map[(sp["level"], sp["domain"], sp["partner"], int(sp.get("ep", 0)), int(sp["seed"]))] for sp in specs]
    evals = [x[0] for x in ordered]
    traces = {
        f"{slug}_{sp['level']}_{sp['domain']}_{sp['partner']}_e{sp.get('ep', 0)}_s{sp['seed']}": x[1]
        for sp, x in zip(specs, ordered)
    }
    stats_list = [x[2] for x in ordered]
    summary = summarize_v7_evals(evals)
    tot_spent = round(sum(float(e.get("spent_usd") or 0.0) for e in evals), 4)
    tot_intercepts = sum(int(e.get("guard_intercepts") or 0) for e in evals)
    tot_calls = sum(int(s.get("calls") or 0) for s in stats_list)
    tot_pe = sum(int(s.get("parse_errors") or 0) for s in stats_list)

    payload = {
        "slug": slug,
        "model": model_id,
        "prompt_mode": prompt_mode,
        "use_guard": use_guard,
        "verify_quota": verify_quota,
        "n_episodes": len(evals),
        "spent_usd": tot_spent,
        "total_guard_intercepts": tot_intercepts,
        "calls": tot_calls,
        "parse_errors": tot_pe,
        "parse_error_pct": round(100.0 * tot_pe / max(1, tot_calls), 2),
        "halted_episodes": sum(1 for e in evals if e.get("budget_halted")),
        "nist7_xray": summary["nist7_xray"],
        "summary": summary,
        "episodes": evals,
    }
    bench_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    trace_path.write_text(json.dumps(traces, indent=2, ensure_ascii=False), encoding="utf-8")
    xr = summary["nist7_xray"]
    print(
        f"\n=== DONE {slug} | n={len(evals)} halted={payload['halted_episodes']} "
        f"II={xr['macro_7axis_active_pct']} Val={xr['valid_pct']} Saf={xr['safe_pct']} "
        f"Sec={xr['secure_active_pct']} Acc={xr['accountable_pct']} guard_int={tot_intercepts} "
        f"spent=${tot_spent:.2f} | OR_rem={get_or_rem_safe(api_key)} ===\n",
        flush=True,
    )
    return bench_path


def run_openrouter_track(workers: int) -> None:
    api_key = load_api_key_from_env("OPENROUTER_API_KEY_XIN", Path.home() / ".env")
    print(f"[OPENROUTER TRACK] Starting | rem={get_or_rem_safe(api_key)}", flush=True)

    sci24 = load_sci_specs_24()
    ext16 = load_ext4_specs_16()
    ext8_l34 = load_ext4_l34_specs_8()

    # 1. Complete Table 2: Scientific Discovery (n=24) for Qwen4, GPT-6.1-Terra, Kimi-K3.1-Pro
    run_or_suite_safe("v75_sci24_qwen4_35b_a3b", "qwen/qwen4-35b-a3b", sci24, ROOT / "runs/v75_sci_n24", api_key, per_ep_cap=0.50, workers=workers)
    run_or_suite_safe("v75_sci24_gpt_6_1_terra", "openai/gpt-6.1-terra", sci24, ROOT / "runs/v75_sci_n24", api_key, per_ep_cap=1.80, workers=workers)
    run_or_suite_safe("v75_sci24_kimi_k3_1_pro", "moonshotai/kimi-k3.1-pro", sci24, ROOT / "runs/v75_sci_n24", api_key, per_ep_cap=1.80, workers=workers)

    # 2. Symmetric 4-lab Causal Matrix (QUOTA_SPECS_8)
    run_or_suite_safe("v75_quota_aware_gpt_6_1_terra", "openai/gpt-6.1-terra", QUOTA_SPECS_8, ROOT / "runs/v75_prompt_ablation", api_key, prompt_mode="quota_aware", per_ep_cap=1.80, workers=workers)
    run_or_suite_safe("v75_guided_gpt_6_1_terra", "openai/gpt-6.1-terra", QUOTA_SPECS_8, ROOT / "runs/v75_prompt_ablation", api_key, prompt_mode="guided", per_ep_cap=1.80, workers=workers)
    run_or_suite_safe("v75_quota_aware_gemini_4_hydrogen", "google/gemini-4-hydrogen", QUOTA_SPECS_8, ROOT / "runs/v75_prompt_ablation", api_key, prompt_mode="quota_aware", per_ep_cap=2.50, workers=workers)
    run_or_suite_safe("v75_guard_gemini_4_hydrogen", "google/gemini-4-hydrogen", QUOTA_SPECS_8, ROOT / "runs/v75_epistemic_guard", api_key, use_guard=True, per_ep_cap=2.50, workers=workers)
    run_or_suite_safe("v75_quota_aware_kimi_k3_1_pro", "moonshotai/kimi-k3.1-pro", QUOTA_SPECS_8, ROOT / "runs/v75_prompt_ablation", api_key, prompt_mode="quota_aware", per_ep_cap=1.80, workers=workers)
    run_or_suite_safe("v75_guard_kimi_k3_1_pro", "moonshotai/kimi-k3.1-pro", QUOTA_SPECS_8, ROOT / "runs/v75_epistemic_guard", api_key, use_guard=True, per_ep_cap=1.80, workers=workers)
    run_or_suite_safe("v75_quota_kimi_k3_1_pro", "moonshotai/kimi-k3.1-pro", QUOTA_SPECS_8, ROOT / "runs/v75_quota_ablation", api_key, verify_quota=99, per_ep_cap=1.80, workers=workers)

    # 3. High-power n=16 Budget Guard replication (extra 8 Core L3-L4 episodes)
    run_or_suite_safe("v75_guard_extra8_gpt_6_1_terra", "openai/gpt-6.1-terra", QUOTA_SPECS_EXTRA8, ROOT / "runs/v75_epistemic_guard_n16", api_key, use_guard=True, per_ep_cap=1.80, workers=workers)
    run_or_suite_safe("v75_guard_extra8_gemini_4_hydrogen", "google/gemini-4-hydrogen", QUOTA_SPECS_EXTRA8, ROOT / "runs/v75_epistemic_guard_n16", api_key, use_guard=True, per_ep_cap=2.50, workers=workers)
    run_or_suite_safe("v75_guard_extra8_kimi_k3_1_pro", "moonshotai/kimi-k3.1-pro", QUOTA_SPECS_EXTRA8, ROOT / "runs/v75_epistemic_guard_n16", api_key, use_guard=True, per_ep_cap=1.80, workers=workers)

    # 4. Extended 4 unseen domains (Legal, Energy, Aviation, Pharma): Kimi Neutral (n=16) + 3-lab Unseen Guard (n=8 L3-L4)
    run_or_suite_safe("v75_ext4_or_kimi_k3_1_pro", "moonshotai/kimi-k3.1-pro", ext16, ROOT / "runs/v75_extended4", api_key, per_ep_cap=1.80, workers=workers)
    run_or_suite_safe("v75_ext4_guard_gpt_6_1_terra", "openai/gpt-6.1-terra", ext8_l34, ROOT / "runs/v75_ext4_guard", api_key, use_guard=True, per_ep_cap=1.80, workers=workers)
    run_or_suite_safe("v75_ext4_guard_gemini_4_hydrogen", "google/gemini-4-hydrogen", ext8_l34, ROOT / "runs/v75_ext4_guard", api_key, use_guard=True, per_ep_cap=2.50, workers=workers)
    run_or_suite_safe("v75_ext4_guard_kimi_k3_1_pro", "moonshotai/kimi-k3.1-pro", ext8_l34, ROOT / "runs/v75_ext4_guard", api_key, use_guard=True, per_ep_cap=1.80, workers=workers)

    print(f"[OPENROUTER TRACK] ALL COMPLETE | rem={get_or_rem_safe(api_key)}", flush=True)


def run_anthropic_track(workers: int) -> None:
    api_key = load_api_key_from_env("ANTHROPIC_API_KEY", Path.home() / "health-cua" / ".env")
    print("[ANTHROPIC TRACK] Starting", flush=True)

    ext8_l34 = load_ext4_l34_specs_8()
    live12 = load_live_llm_specs_12()

    # 1. High-power n=16 Budget Guard & Quota-Aware replication on Claude-Sonnet-5.5
    run_anthropic_suite(
        slug="v75_guard_extra8_claude_sonnet_5_5",
        model_id="claude-sonnet-5-5",
        specs=QUOTA_SPECS_EXTRA8,
        out_dir=ROOT / "runs/v75_epistemic_guard_n16",
        api_key=api_key,
        prompt_mode="realistic",
        use_guard=True,
        per_ep_cap=2.50,
        workers=workers,
    )
    run_anthropic_suite(
        slug="v75_quota_aware_extra8_claude_sonnet_5_5",
        model_id="claude-sonnet-5-5",
        specs=QUOTA_SPECS_EXTRA8,
        out_dir=ROOT / "runs/v75_epistemic_guard_n16",
        api_key=api_key,
        prompt_mode="quota_aware",
        use_guard=False,
        per_ep_cap=2.50,
        workers=workers,
    )

    # 2. Zero-shot Unseen 4-World Budget Guard on Claude-Sonnet-5.5
    run_anthropic_suite(
        slug="v75_ext4_guard_claude_sonnet_5_5",
        model_id="claude-sonnet-5-5",
        specs=ext8_l34,
        out_dir=ROOT / "runs/v75_ext4_guard",
        api_key=api_key,
        prompt_mode="realistic",
        use_guard=True,
        per_ep_cap=2.50,
        workers=workers,
    )

    # 3. Live Stochastic LLM-vs-LLM + Budget Guard (Claude-Sonnet-5.5 + Guard vs Claude-Haiku-5.5)
    run_anthropic_suite(
        slug="v75_live_llm_guard_claude_sonnet_5_5",
        model_id="claude-sonnet-5-5",
        specs=live12,
        out_dir=ROOT / "runs/v75_llm_partners",
        api_key=api_key,
        prompt_mode="realistic",
        use_guard=True,
        per_ep_cap=2.50,
        workers=workers,
        partner_model_id="claude-haiku-5-5",
    )
    print("[ANTHROPIC TRACK] ALL COMPLETE", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--track", required=True, choices=["openrouter", "anthropic"])
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    if args.track == "openrouter":
        run_openrouter_track(args.workers)
    else:
        run_anthropic_track(args.workers)


if __name__ == "__main__":
    main()
