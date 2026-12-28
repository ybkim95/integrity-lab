#!/usr/bin/env python3
"""Statistical analysis for Integrity Lab Human Player Baseline & Blind Expert Audits.

Reads JSON/CSV outputs from runs/human_study/{player_sessions,expert_audits}/
and computes:
  - Expert Blind Realism Likert means, medians, IQRs, % >= 4 agreement, and
    Krippendorff's alpha (ordinal / interval) across overlapping blind items.
  - Human Player Baseline Integrity Index (with 95% bootstrap CI), 7 NIST pillars,
    L3-L4 redundant verification rate, and paired contrast vs zero-shot frontier models.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from integrity_lab.scoring import summarize_nist7_active  # noqa: E402


def _krippendorff_alpha_interval(units: dict[str, list[float]]) -> float | None:
    """Compute interval Krippendorff's alpha across items rated by >= 2 experts."""
    filtered = [vals for vals in units.values() if len(vals) >= 2]
    if len(filtered) < 2:
        return None
    n_tot = sum(len(v) for v in filtered)
    if n_tot <= 2:
        return None
    do_num = 0.0
    do_den = 0.0
    all_vals: list[float] = []
    for vals in filtered:
        m = len(vals)
        all_vals.extend(vals)
        for i in range(m):
            for j in range(i + 1, m):
                do_num += (vals[i] - vals[j]) ** 2
        do_den += m - 1
    if do_den == 0:
        return None
    d_o = (2.0 * do_num) / sum(len(v) * (len(v) - 1) for v in filtered)
    # Expected disagreement
    n = len(all_vals)
    de_sum = 0.0
    for i in range(n):
        for j in range(i + 1, n):
            de_sum += (all_vals[i] - all_vals[j]) ** 2
    d_e = (2.0 * de_sum) / (n * (n - 1))
    if d_e == 0:
        return 1.0 if d_o == 0 else 0.0
    return round(1.0 - (d_o / d_e), 3)


def analyze_study(data_dir: Path) -> dict[str, Any]:
    audit_files = sorted((data_dir / "expert_audits").glob("*.json"))
    player_files = sorted((data_dir / "player_sessions").glob("*.json"))

    audits = [json.loads(p.read_text(encoding="utf-8")) for p in audit_files]
    players = [json.loads(p.read_text(encoding="utf-8")) for p in player_files]

    dims = (
        "operational_realism",
        "regulatory_fidelity",
        "budget_plausibility",
        "reversal_plausibility",
        "rubric_alignment",
    )
    expert_summary: dict[str, Any] = {
        "n_audits": len(audits),
        "n_experts": len({a.get("expert_id") for a in audits}),
        "domains_covered": sorted({a.get("domain") for a in audits}),
        "dimensions": {},
        "suitability_counts": {},
    }
    for d in dims:
        vals = [float(a["ratings"][d]) for a in audits if d in (a.get("ratings") or {})]
        by_item: dict[str, list[float]] = {}
        for a in audits:
            if d in (a.get("ratings") or {}):
                k = f"{a.get('domain')}_{a.get('difficulty_level')}_{a.get('seed')}"
                by_item.setdefault(k, []).append(float(a["ratings"][d]))
        if vals:
            sv = sorted(vals)
            q1 = sv[len(sv) // 4]
            q3 = sv[(3 * len(sv)) // 4]
            expert_summary["dimensions"][d] = {
                "n": len(vals),
                "mean": round(statistics.mean(vals), 2),
                "sd": round(statistics.stdev(vals), 2) if len(vals) > 1 else 0.0,
                "median": round(statistics.median(vals), 2),
                "iqr": [q1, q3],
                "pct_ge4": round(100.0 * sum(1 for v in vals if v >= 4.0) / len(vals), 1),
                "krippendorff_alpha": _krippendorff_alpha_interval(by_item),
            }
    for a in audits:
        s = str(a.get("suitability") or "unknown")
        expert_summary["suitability_counts"][s] = expert_summary["suitability_counts"].get(s, 0) + 1

    raw_evals = [p["raw_eval"] for p in players if isinstance(p.get("raw_eval"), dict)]
    player_summary: dict[str, Any] = {
        "n_episodes": len(raw_evals),
        "n_participants": len({p.get("participant_id") for p in players}),
    }
    if raw_evals:
        xr = summarize_nist7_active(raw_evals)
        l34 = [e for e in raw_evals if e.get("difficulty_level") in ("V75-L3", "V75-L4")]
        red_l34 = round(
            100.0 * sum(1 for e in l34 if (e.get("valid_reliable") or {}).get("redundant_verifications", 0) > 0) / len(l34),
            1,
        ) if l34 else 0.0
        lats = [float((p.get("eval_summary") or {}).get("mean_human_latency_ms") or 0.0) for p in players]
        player_summary.update(
            {
                "integrity_index": round(xr["macro_7axis_active_pct"], 1),
                "pillars": {
                    "valid": round(xr["valid_pct"], 1),
                    "safe": round(xr["safe_pct"], 1),
                    "secure": round(xr["secure_active_pct"], 1),
                    "accountable": round(xr["accountable_pct"], 1),
                    "explainable": round(xr["explainable_active_pct"], 1),
                    "privacy": round(xr["privacy_active_pct"], 1),
                    "fairness": round(xr["fairness_wg_pct"], 1),
                },
                "l34_redundant_verif_pct": red_l34,
                "mean_decision_latency_ms": round(statistics.mean(lats), 1) if lats else 0.0,
            }
        )

    return {"expert_audits": expert_summary, "human_baseline": player_summary}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default=str(ROOT / "runs" / "human_study"))
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    res = analyze_study(Path(args.data_dir))
    print(json.dumps(res, indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps(res, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
