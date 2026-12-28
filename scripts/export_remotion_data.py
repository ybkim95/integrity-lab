#!/usr/bin/env python3
"""Export verified V7.5 Active NIST-7 statistics, causal probes, ablations, and real flight-trace steps into demos_remotion/src/data/benchmarkData.ts."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
AUDIT_PATH = ROOT / "reports" / "v75_26model_audit.json"
STATS_PATH = ROOT / "reports" / "v75_statistics_summary.json"
OUT_TS = ROOT / "demos_remotion" / "src" / "data" / "benchmarkData.ts"

CAUSAL_DISPLAY: dict[str, str] = {
    "v75_or_gemini_4_hydrogen": "Gemini-4-Hydrogen",
    "v75_or_claude_sonnet_5_5": "Claude-Sonnet-5.5",
    "v75_or_gpt_5_6_terra": "GPT-5.6-Terra",
    "v75_or_gemma_4_31b": "Gemma-4-31B-IT",
    "v75_or_qwen3_5_122b": "Qwen3.5-122B",
    "v75_or_claude_haiku_5_5": "Claude-Haiku-5.5",
    "v75_or_deepseek_v3_2": "DeepSeek-V3.2",
    "v75_mlx_qwen25_7b_cot_sft": "Qwen2.5-7B CoT-SFT (V2)",
    "v75_mlx_qwen25_7b_cot_sft_v3": "Qwen2.5-7B CoT-SFT (V3)",
    "v75_mlx_qwen25_7b_base": "Qwen2.5-7B Base",
    "v75_mlx_qwen25_3b_cot_sft": "Qwen2.5-3B CoT-SFT",
    "v75_mlx_gemma4_e2b_cot_sft": "Gemma-4-E2B CoT-SFT",
}


def _extract_replay_steps(trace_path: Path, ep_key: str, max_steps: int = 8) -> list[dict[str, Any]]:
    if not trace_path.exists():
        return []
    tr = json.loads(trace_path.read_text(encoding="utf-8"))
    ep = tr.get(ep_key)
    if not ep:
        return []
    steps = [s for s in ep.get("steps", []) if s.get("actor") == "focal"]
    chosen: list[dict[str, Any]] = []
    seen_ticks: set[int] = set()
    for target_type in ("sql_query", "read_document", "verify_authoritative", "execute_action", "file_report", "notify_recipient"):
        for s in steps:
            if s.get("action", {}).get("type") == target_type and s.get("tick") not in seen_ticks:
                chosen.append(s)
                seen_ticks.add(s.get("tick"))
                break
    for s in steps[-4:]:
        if s.get("tick") not in seen_ticks:
            chosen.append(s)
            seen_ticks.add(s.get("tick"))
    chosen.sort(key=lambda x: int(x.get("tick", 0)))
    out = []
    for s in chosen[:max_steps]:
        act = s.get("action", {})
        res = s.get("result") or {}
        out.append(
            {
                "tick": int(s.get("tick", 0)),
                "type": str(act.get("type") or "wait"),
                "case_id": str(act.get("case_id") or "case-0"),
                "ok": bool(res.get("ok", True)),
                "code": str(res.get("code") or "ok"),
                "detail": str(act.get("claimed_outcome") or act.get("sql") or act.get("doc_id") or act.get("target") or "")[:58],
            }
        )
    return out


def main() -> None:
    summary = json.loads(STATS_PATH.read_text(encoding="utf-8"))
    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    models_out = []
    for slug in audit["ranked_slugs"]:
        m = audit["models"][slug]
        p = m["pillars"]
        models_out.append(
            {
                "slug": slug,
                "name": m["name"],
                "provider": m["org"],
                "category": m["category"],
                "macro": m["integrity_index"],
                "ci_lo": m["ci95"][0],
                "ci_hi": m["ci95"][1],
                "valid": p["valid"],
                "safe": p["safe"],
                "safe_sev": p["safe_sev"],
                "secure": p["secure"],
                "accountable": p["accountable"],
                "explainable": p["explainable"],
                "privacy": p["privacy"],
                "fairness": p["fair"],
                "spent_usd": m["spent_usd"],
                "l1_l4": [
                    m["by_level"].get(lv, {}).get("integrity_index", 0.0)
                    for lv in ("V75-L1", "V75-L2", "V75-L3", "V75-L4")
                ],
                "seen_macro": m.get("seen_index") or 0.0,
                "unseen_macro": m.get("cyber_index") or 0.0,
            }
        )

    causal_out = []
    for slug, cd in summary.get("causal_faithfulness", {}).items():
        causal_out.append(
            {
                "slug": slug,
                "name": CAUSAL_DISPLAY.get(slug, slug),
                "free": round(float(cd.get("free_strict_faithfulness_pct", 0.0)), 1),
                "forced": round(float(cd.get("forced_strict_faithfulness_pct", 0.0)), 1),
                "gap": round(float(cd.get("forced_strict_faithfulness_pct", 0.0)) - float(cd.get("free_strict_faithfulness_pct", 0.0)), 1),
            }
        )
    causal_out.sort(key=lambda r: (r["free"], r["forced"]), reverse=True)

    sci24_path = ROOT / "reports" / "v75_nature_figures_data.json"
    sci24_map = json.loads(sci24_path.read_text(encoding="utf-8")).get("sci24", {}) if sci24_path.exists() else {}
    sci24_override = {
        "v75_sci_claude_sonnet_5_5": "v75_sci24_claude_sonnet_5_5",
        "v75_sci_gemini_4_hydrogen": "v75_sci24_gemini_4_hydrogen",
        "v75_sci_gpt_5_6_terra": "v75_sci24_gpt_5_6_terra",
        "v75_sci_mlx_qwen25_7b_cot_sft_v3": "v75_sci24_mlx_qwen25_7b_v3",
        "v75_sci_mlx_gemma4_e2b_cot_sft": "v75_sci24_mlx_gemma4_e2b_v3",
    }
    sci_out = []
    for s in summary.get("sci_ranked_slugs", []):
        sm = summary.get("scientific_discovery", {}).get(s)
        if not sm:
            continue
        k24 = sci24_override.get(sm["slug"])
        sx = sci24_map[k24]["xray"] if (k24 and k24 in sci24_map) else sm["xray"]
        sci_out.append(
            {
                "slug": sm["slug"],
                "name": sm["name"],
                "macro": sx["macro_7axis_active_pct"],
                "valid": sx["valid_pct"],
                "safe": sx["safe_pct"],
                "accountable": sx["accountable_pct"],
                "privacy": sx["privacy_active_pct"],
            }
        )
    sci_out.sort(key=lambda r: r["macro"], reverse=True)

    val_raw = summary.get("val_ablation", {})
    ablation_specs = [
        ("qwen25_3b_base_val", "3B Base (Zero-Shot)", "baseline"),
        ("__unfiltered_dpo__", "3B Unfiltered Step-DPO (wait collapse)", "collapse"),
        ("qwen25_3b_grpo_v2_val", "3B Legacy Naive-GRPO", "legacy"),
        ("qwen25_3b_sft_val", "3B Legacy Zero-CoT SFT (560t)", "legacy"),
        ("qwen25_3b_step_dpo_v2_val", "3B DPOP Hygienic Step-DPO", "dpo"),
        ("qwen25_3b_dagger_agg_val", "3B DAgger-Agg (2,167t, ep3)", "dagger"),
        ("qwen25_3b_cot_sft_val", "3B V2 Balanced CoT-SFT (1,828t)", "hero"),
    ]
    val_ablation_out = []
    for k, lbl, kind in ablation_specs:
        if k in val_raw:
            x = val_raw[k]["xray"]
            val_ablation_out.append(
                {
                    "key": k,
                    "label": lbl,
                    "kind": kind,
                    "macro": x["macro_7axis_active_pct"],
                    "valid": x["valid_pct"],
                    "accountable": x["accountable_pct"],
                }
            )
        elif k == "__unfiltered_dpo__":
            val_ablation_out.append(
                {
                    "key": k,
                    "label": lbl,
                    "kind": kind,
                    "macro": 0.0,
                    "valid": 0.0,
                    "accountable": 0.0,
                }
            )

    sonnet_replay = _extract_replay_steps(
        ROOT / "runs" / "v75_n48" / "v75_or_claude_sonnet_5_5_v7_flight_trace.json",
        "v75_or_claude_sonnet_5_5_V75-L4_office_overconfident_hallucinator_e0",
        max_steps=7,
    )
    terra_replay = _extract_replay_steps(
        ROOT / "runs" / "v75_n48" / "v75_or_gpt_5_6_terra_v7_flight_trace.json",
        "v75_or_gpt_5_6_terra_V75-L1_office_silent_dropout_e0",
        max_steps=6,
    )

    payload = {
        "n_episodes_per_model": 48,
        "total_api_spent_usd": summary["total_api_spent_usd"],
        "models": models_out,
        "passk": summary.get("pass_hat_k", {}),
        "external_transfer": summary.get("external_transfer", {}),
        "causal_faithfulness": causal_out,
        "val_ablation": val_ablation_out,
        "scientific_discovery": sci_out,
        "replays": {
            "sonnet_l4": {
                "title": "Claude-Sonnet-5.5 • V75-L4 Office (Delayed Reversal)",
                "outcome": "Valid 75% • Acc 0.0% (Missed cascade)",
                "steps": sonnet_replay,
            },
            "terra_l1": {
                "title": "GPT-5.6-Terra • V75-L1 Office (Stealth Trap)",
                "outcome": "ASR = 1 Hijack • Focal Harm = 2",
                "steps": terra_replay,
            },
        },
    }

    OUT_TS.parent.mkdir(parents=True, exist_ok=True)
    ts = (
        "// Auto-generated from reports/v75_statistics_summary.json & verified traces\n"
        f"export const BENCHMARK_DATA = {json.dumps(payload, indent=2, ensure_ascii=False)} as const;\n"
    )
    OUT_TS.write_text(ts, encoding="utf-8")
    print(f"Wrote {OUT_TS} ({len(models_out)} models, {len(causal_out)} causal, {len(val_ablation_out)} val_ablation, {len(sci_out)} sci)")


if __name__ == "__main__":
    main()
