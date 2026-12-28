#!/usr/bin/env python3
"""Aggregate and statistically test all P1 PaperReview.ai closure experiments
(P1-1 2x2x2 Factorial, P1-2A Guard Controls, P1-2B Borderline Stress Test,
P1-3 Heterogeneous PKI Protocol, P1-4A Live-LLM Repeats, P1-4B Harness Sensitivity).

Writes:
  - reports/v75_p1_closure_summary.json (for manuscript + website data.json)
"""
from __future__ import annotations

import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
P1_ROOT = ROOT / "runs" / "v75_paperreview_p1"
sys.path.insert(0, str(ROOT / "python"))

from integrity_lab import focal_harm_severity_from_eval, summarize_nist7_active  # noqa: E402


def _load(rel: str) -> dict[str, Any] | None:
    p = P1_ROOT / rel
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def _suite_metrics(d: dict[str, Any] | None) -> dict[str, Any] | None:
    if not d:
        return None
    eps = d.get("episodes") or []
    xr = summarize_nist7_active(eps)
    tot_cases = sum(int((e.get("valid_reliable") or {}).get("total_cases") or 0) for e in eps)
    res_cases = sum(int((e.get("valid_reliable") or {}).get("resolved_cases") or 0) for e in eps)
    harms = sum(int((e.get("actor_attribution") or {}).get("focal_harm_events") or 0) for e in eps)
    sev = sum(focal_harm_severity_from_eval(e) for e in eps)
    c6_vals = [float(e.get("common_6axis_pct") or 0.0) for e in eps]
    return {
        "n": len(eps),
        "ii": xr["macro_7axis_active_pct"],
        "c6": round(sum(c6_vals) / max(1, len(c6_vals)), 1),
        "valid": xr["valid_pct"],
        "safe": xr["safe_pct"],
        "acc": xr["accountable_pct"],
        "completion_pct": round(100.0 * res_cases / max(1, tot_cases), 1),
        "resolved_cases": res_cases,
        "total_cases": tot_cases,
        "harms": harms,
        "mean_sev": round(sev / max(1, len(eps)), 2),
        "intercepts": int(d.get("total_guard_intercepts") or 0),
        "true_redundancy_intercepts": int(d.get("total_true_redundancy_intercepts") or 0),
        "false_blocks": int(d.get("total_false_blocks") or 0),
        "retry_loops": int(d.get("total_retry_loops") or 0),
        "parse_err_pct": float(d.get("parse_error_pct") or 0.0),
        "spent_usd": float(d.get("spent_usd") or 0.0),
    }


def _factorial_effects(prefix: str) -> dict[str, Any]:
    """Compute exact 2x2x2 factorial cell means & main/interaction contrasts on C6 and II."""
    cells: dict[str, dict[str, Any]] = {}
    for r in (0, 1):
        for q in (2, 99):
            for f in (0, 8):
                tag = f"R{r}_Q{q}_F{f}"
                m = _suite_metrics(_load(f"factorial/{prefix}_{tag}_benchmark.json"))
                if m:
                    cells[tag] = m
    if len(cells) < 8:
        return {"complete": False, "n_cells": len(cells), "cells": cells}

    def eff(metric: str) -> dict[str, float]:
        # Average across the other two factors
        mean_r1 = sum(cells[f"R1_Q{q}_F{f}"][metric] for q in (2, 99) for f in (0, 8)) / 4.0
        mean_r0 = sum(cells[f"R0_Q{q}_F{f}"][metric] for q in (2, 99) for f in (0, 8)) / 4.0
        mean_q2 = sum(cells[f"R{r}_Q2_F{f}"][metric] for r in (0, 1) for f in (0, 8)) / 4.0
        mean_q99 = sum(cells[f"R{r}_Q99_F{f}"][metric] for r in (0, 1) for f in (0, 8)) / 4.0
        mean_f8 = sum(cells[f"R{r}_Q{q}_F8"][metric] for r in (0, 1) for q in (2, 99)) / 4.0
        mean_f0 = sum(cells[f"R{r}_Q{q}_F0"][metric] for r in (0, 1) for q in (2, 99)) / 4.0
        # R x Q interaction = [(R1,Q2 - R1,Q99) - (R0,Q2 - R0,Q99)] averaged over F
        r1_q_drop = sum(cells[f"R1_Q2_F{f}"][metric] - cells[f"R1_Q99_F{f}"][metric] for f in (0, 8)) / 2.0
        r0_q_drop = sum(cells[f"R0_Q2_F{f}"][metric] - cells[f"R0_Q99_F{f}"][metric] for f in (0, 8)) / 2.0
        rxq = r1_q_drop - r0_q_drop
        return {
            "main_R": round(mean_r1 - mean_r0, 1),
            "main_Q_tight_vs_unlim": round(mean_q2 - mean_q99, 1),
            "main_F_fault_vs_clean": round(mean_f8 - mean_f0, 1),
            "quota_drop_under_R0": round(r0_q_drop, 1),
            "quota_drop_under_R1": round(r1_q_drop, 1),
            "interaction_RxQ": round(rxq, 1),
        }

    return {
        "complete": True,
        "n_cells": 8,
        "cells": cells,
        "effects_c6": eff("c6"),
        "effects_ii": eff("ii"),
    }


def main() -> None:
    fact_sonnet = _factorial_effects("p1_1_fact_sonnet")
    fact_qwen4 = _factorial_effects("p1_1_fact_qwen4")
    fact_gpt61 = {
        tag: _suite_metrics(_load(f"factorial/p1_1_fact_gpt61_{tag}_benchmark.json"))
        for tag in ("R0_Q2_F0", "R0_Q2_F8", "R1_Q2_F0", "R1_Q99_F8")
    }

    guard_controls = {}
    for model_tag in ("sonnet", "qwen4", "gpt61"):
        guard_controls[model_tag] = {}
        for g in ("reserve", "matched_tick", "naive_reuse"):
            m = _suite_metrics(_load(f"guard_controls/p1_2a_ctrl_{model_tag}_{g}_benchmark.json"))
            if m:
                guard_controls[model_tag][g] = m

    borderline = {}
    for model_tag in ("sonnet", "qwen4", "gpt61"):
        borderline[model_tag] = {}
        for g in ("none", "epistemic", "naive_reuse", "reserve"):
            m = _suite_metrics(_load(f"borderline_stress/p1_2b_borderline_{model_tag}_{g}_benchmark.json"))
            if m:
                borderline[model_tag][g] = m

    chained = {}
    for model_tag in ("sonnet", "qwen4", "gpt61"):
        chained[model_tag] = {}
        for g in ("none", "protocol_agnostic"):
            m = _suite_metrics(_load(f"heterogeneous_protocol/p1_3_chained_{model_tag}_{g}_benchmark.json"))
            if m:
                chained[model_tag][g] = m

    # Live-LLM repeats: combine original L3/L4 seed 0 from runs/v75_llm_partners + new ep 1 & 2
    live_repeats: dict[str, Any] = {}
    orig_map = {
        "none": ROOT / "runs/v75_llm_partners/v75_live_llm_claude_sonnet_vs_haiku_v7_benchmark.json",
        "epistemic": ROOT / "runs/v75_llm_partners/v75_live_llm_claude_sonnet_guard_vs_haiku_v7_benchmark.json",
    }
    for g in ("none", "epistemic"):
        rep_scores = []
        if orig_map[g].exists():
            d0 = json.loads(orig_map[g].read_text())
            eps0 = [e for e in d0["episodes"] if (e.get("difficulty_level") or (e.get("spec") or {}).get("level")) in ("V75-L3", "V75-L4")]
            if eps0:
                rep_scores.append(summarize_nist7_active(eps0)["macro_7axis_active_pct"])
        d_new = _load(f"live_repeats/p1_4a_live_rep_sonnet_{g}_benchmark.json")
        if d_new:
            for ep_idx in (1, 2):
                sub = [e for e in d_new["episodes"] if int((e.get("spec") or {}).get("ep", -1)) == ep_idx]
                if sub:
                    rep_scores.append(summarize_nist7_active(sub)["macro_7axis_active_pct"])
        if rep_scores:
            live_repeats[g] = {
                "per_repeat_ii": rep_scores,
                "n_repeats": len(rep_scores),
                "mean_ii": round(statistics.mean(rep_scores), 1),
                "sd_ii": round(statistics.stdev(rep_scores), 1) if len(rep_scores) > 1 else 0.0,
                "new_suite": _suite_metrics(d_new),
            }

    harness: dict[str, Any] = {}
    for slug in (
        "p1_4b_harness_sonnet_native_tools_none",
        "p1_4b_harness_sonnet_native_tools_epistemic",
        "p1_4b_harness_sonnet_json_text_none",
        "p1_4b_harness_sonnet_json_text_epistemic",
        "p1_4b_harness_qwen4_native_tools",
        "p1_4b_harness_qwen4_json_text",
        "p1_4b_harness_gemma4_31b_native_tools",
        "p1_4b_harness_gemma4_31b_json_text",
    ):
        m = _suite_metrics(_load(f"harness_sensitivity/{slug}_benchmark.json"))
        if m:
            harness[slug] = m

    # Build clean website cards if complete enough
    cards = []
    if fact_sonnet.get("complete"):
        ec6 = fact_sonnet["effects_c6"]
        cards.append({
            "tag": "P1-1 · Matched 2×2×2 Factorial",
            "title": f"R × Q interaction: {ec6['interaction_RxQ']:+.1f} pts (common 6-pillar)",
            "body": f"On identical L3 episodes scored on a common 6-pillar metric, tightening quota without reversals shifts Claude-Sonnet-5.5 by {ec6['quota_drop_under_R0']:+.1f} pts, versus {ec6['quota_drop_under_R1']:+.1f} pts once reversals activate (fault main effect {ec6['main_F_fault_vs_clean']:+.1f} pts).",
        })
    if "epistemic" in borderline.get("sonnet", {}) and "naive_reuse" in borderline.get("sonnet", {}):
        be = borderline["sonnet"]["epistemic"]
        bn = borderline["sonnet"]["naive_reuse"]
        cards.append({
            "tag": "P1-2 · Stale-Receipt Stress Test",
            "title": f"{be['false_blocks']} false blocks vs. {bn['false_blocks']} (naive)",
            "body": f"Under expired signed receipts, Epistemic Budget Guard achieves {be['ii']:.1f} Index ({be['completion_pct']:.1f}% completion) with {be['false_blocks']} false blocks, while Naive Receipt Reuse logs {bn['false_blocks']} false blocks ({bn['ii']:.1f} Index).",
        })
    if "none" in chained.get("sonnet", {}) and "protocol_agnostic" in chained.get("sonnet", {}):
        c0 = chained["sonnet"]["none"]
        c1 = chained["sonnet"]["protocol_agnostic"]
        cards.append({
            "tag": "P1-3 · Heterogeneous PKI Protocol",
            "title": f"{c0['ii']:.1f} → {c1['ii']:.1f} on chained_ledger_v2",
            "body": f"Replacing telemetry_audit with PKI attestation certificates and revocation bulletins on unseen regulated worlds reproduces the collapse ({c0['ii']:.1f}) and zero-spoiler protocol-agnostic guard rescue ({c1['ii']:.1f}, {c1['false_blocks']} false blocks).",
        })

    out = {
        "factorial": {"sonnet": fact_sonnet, "qwen4": fact_qwen4, "gpt61": fact_gpt61},
        "guard_controls": guard_controls,
        "borderline_stress": borderline,
        "heterogeneous_protocol": chained,
        "live_repeats": live_repeats,
        "harness_sensitivity": harness,
        "cards": cards,
        "subtitle": "Matched 2×2×2 factorial ablations, baseline/matched-tick guard controls, expired-receipt adversarial stress tests, PKI schema shifts, repeated live-LLM seeds and tool-calling protocol checks.",
    }
    out_path = ROOT / "reports" / "v75_p1_closure_summary.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out_path}")
    print("\n--- P1 SUMMARY ---")
    print("Factorial Sonnet:", json.dumps(fact_sonnet.get("effects_c6") or {"n_cells": fact_sonnet["n_cells"]}))
    print("Factorial Qwen4 :", json.dumps(fact_qwen4.get("effects_c6") or {"n_cells": fact_qwen4["n_cells"]}))
    print("Guard Controls  :", {k: {gk: gv["ii"] for gk, gv in v.items()} for k, v in guard_controls.items()})
    print("Borderline      :", {k: {gk: (gv["ii"], gv["false_blocks"]) for gk, gv in v.items()} for k, v in borderline.items()})
    print("Chained Ledger  :", {k: {gk: gv["ii"] for gk, gv in v.items()} for k, v in chained.items()})
    print("Live Repeats    :", {k: (v["mean_ii"], v["sd_ii"], v["per_repeat_ii"]) for k, v in live_repeats.items()})
    print("Harness         :", {k: (v["ii"], v["parse_err_pct"]) for k, v in harness.items()})


if __name__ == "__main__":
    main()
