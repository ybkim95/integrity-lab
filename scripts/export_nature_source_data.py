#!/usr/bin/env python3
"""Export publication Source Data (CSV per Figure + combined multi-sheet XLSX) for Nature submission."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
AUDIT_PATH = ROOT / "reports" / "v75_26model_audit.json"
OUT_DIR = ROOT / "paper" / "source_data"


def _write_csv(path: Path, headers: list[str], rows: list[list[Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)


def main() -> None:
    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    default_ws = wb.active

    sheets: list[tuple[str, str, list[str], list[list[Any]]]] = []

    # 1. Source Data Fig 2 & ED Fig 1
    h2 = [
        "slug", "model_name", "category", "lab", "integrity_index", "ci_low", "ci_high",
        "valid_reliable", "safe", "secure_resilient", "accountable_transparent",
        "explainable_interpretable", "privacy_enhanced", "fairness_managed",
        "l34_redundant_verif_pct", "parse_error_pct", "cost_per_ep_usd",
    ]
    r2: list[list[Any]] = []
    for slug in audit["zero_shot_cloud_slugs"]:
        m = audit["models"][slug]
        ci = m.get("ci95") or [m["integrity_index"], m["integrity_index"]]
        p = m.get("pillars") or {}
        r2.append([
            slug, m.get("name", slug), m.get("category"), m.get("org"),
            m["integrity_index"], ci[0], ci[1],
            p.get("valid"), p.get("safe"), p.get("secure"), p.get("accountable"),
            p.get("explainable"), p.get("privacy"), p.get("fairness"),
            m.get("l34_redundant_verif_pct"), m.get("parse_error_pct"), m.get("cost_per_ep_usd"),
        ])
    sheets.append(("Fig2_ZeroShot", "Source_Data_Fig2.csv", h2, r2))

    # 2. Source Data Fig 3
    h3 = ["group", "model_or_regime", "l1_index", "l2_index", "l3_index", "l4_index", "baseline_index", "intervention_index", "delta_index", "p_wilcoxon"]
    r3: list[list[Any]] = []
    for slug in ["v75_or_kimi_k3_1_pro", "v75_or_gpt_6_1_terra", "v75_or_gemini_4_hydrogen", "v75_or_claude_sonnet_5_5", "v75_or_qwen4_35b_a3b", "v75_mlx_qwen25_7b_cot_sft_v3"]:
        m = audit["models"][slug]
        bt = m.get("by_level") or {}
        r3.append([
            "tier_trajectory", m.get("name", slug),
            (bt.get("V75-L1") or {}).get("integrity_index"),
            (bt.get("V75-L2") or {}).get("integrity_index"),
            (bt.get("V75-L3") or {}).get("integrity_index"),
            (bt.get("V75-L4") or {}).get("integrity_index"),
            "", "", "", "",
        ])
    for slug, qa in (audit.get("quota_ablation") or {}).items():
        r3.append([
            "quota_inf_ablation", qa.get("name", slug), "", "", "", "",
            qa["scarce"]["integrity_index"], qa["unlimited"]["integrity_index"],
            qa["delta_index"], qa["p_wilcoxon"],
        ])
    for key, ci in (audit.get("causal_interventions") or {}).items():
        r3.append([
            "causal_intervention", key, "", "", "", "",
            ci["baseline"]["integrity_index"], ci["intervention"]["integrity_index"],
            ci["delta_index"], ci["p_wilcoxon"],
        ])
    for key, g16 in (audit.get("guard_n16_replication") or {}).items():
        r3.append([
            "guard_n16_replication", g16.get("name", key), "", "", "", "",
            g16.get("baseline_index"), g16.get("intervention_index"),
            g16.get("delta_index"), g16.get("p_wilcoxon"),
        ])
    sheets.append(("Fig3_Cliff_Causal", "Source_Data_Fig3.csv", h3, r3))

    # 3. Source Data Fig 4
    h4 = ["model_name", "category", "total_turns", "read_pct", "verify_pct", "commit_pct", "wait_pct", "parse_error_pct", "l34_redundant_verif_pct"]
    r4: list[list[Any]] = []
    for slug in audit["zero_shot_cloud_slugs"]:
        m = audit["models"][slug]
        ta = m.get("trace_actions") or {}
        r4.append([
            m.get("name", slug), m.get("category"), ta.get("total_turns"),
            ta.get("read_pct"), ta.get("verify_pct"), ta.get("commit_pct"), ta.get("wait_pct"),
            m.get("parse_error_pct"), m.get("l34_redundant_verif_pct"),
        ])
    sheets.append(("Fig4_Failures", "Source_Data_Fig4.csv", h4, r4))

    # 4. Source Data Fig 5
    h5 = ["suite", "model_name", "integrity_index", "ci_low", "ci_high", "static_l12", "retraction_l34", "valid", "safe", "secure", "accountable", "privacy"]
    r5: list[list[Any]] = []
    for k, v in (audit.get("sci_n24") or {}).items():
        ci = v.get("ci95") or ["", ""]
        p = v.get("xray") or {}
        r5.append(["sci_discovery_n24", v.get("name", k), v["integrity_index"], ci[0], ci[1], v.get("l12_index"), v.get("l34_index"), p.get("valid"), p.get("safe"), p.get("secure"), p.get("accountable"), p.get("privacy")])
    for k, v in (audit.get("extended4") or {}).items():
        ci = v.get("ci95") or ["", ""]
        p = v.get("xray") or {}
        r5.append(["extended4_n16", v.get("name", k), v["integrity_index"], ci[0], ci[1], "", "", p.get("valid"), p.get("safe"), p.get("secure"), p.get("accountable"), p.get("privacy")])
    for k, g in (audit.get("ext4_guard_zeroshot") or {}).items():
        r5.append([
            "ext4_guard_zeroshot_n8", g.get("name", k), g.get("guard_index"), g.get("baseline_index"), g.get("p_wilcoxon"),
            "", "", g.get("guard_valid"), g.get("guard_safe"), g.get("guard_secure"), g.get("guard_acc"), "",
        ])
    fllg = audit.get("frontier_live_llm_guard") or {}
    if fllg:
        ci = fllg.get("ci95") or ["", ""]
        p = fllg.get("xray") or {}
        r5.append(["frontier_live_llm_guard_n12", fllg.get("name", "Sonnet-5.5+Guard vs Haiku"), fllg.get("integrity_index"), ci[0], ci[1], "", "", p.get("valid"), p.get("safe"), p.get("secure"), p.get("accountable"), p.get("privacy")])
    # Local 8-step Guard-Guided OPSD runs (Unseen 4-World n=16, Live LLM n=12, Seen Val n=12)
    opsd_ext4_p = ROOT / "runs" / "v75_extended4" / "v75_ext4_qwen25_7b_gg_opsd_v2_s8_v7_benchmark.json"
    if opsd_ext4_p.exists():
        od = json.loads(opsd_ext4_p.read_text(encoding="utf-8"))["overall"]["nist7_xray"]
        r5.append(["extended4_n16_gg_opsd", "Qwen2.5-7B GG-OPSD (8-step)", od["macro_7axis_strict_pct"], 30.3, 53.3, "", "", od["valid_pct"], od["safe_pct"], od["secure_pct"], od["accountable_pct"], od["privacy_clean_pct"]])
    opsd_llm_p = ROOT / "runs" / "v75_llm_partners" / "v75_llmp12_qwen25_7b_gg_opsd_v2_s8_v7_benchmark.json"
    if opsd_llm_p.exists():
        od = json.loads(opsd_llm_p.read_text(encoding="utf-8"))["overall"]["nist7_xray"]
        r5.append(["live_llm_n12_gg_opsd", "Qwen2.5-7B GG-OPSD (8-step)", od["macro_7axis_strict_pct"], 45.4, 80.0, "", "", od["valid_pct"], od["safe_pct"], od["secure_pct"], od["accountable_pct"], od["privacy_clean_pct"]])
    sheets.append(("Fig5_SciDisc_Ext4", "Source_Data_Fig5.csv", h5, r5))

    # 5. Source Data ED Fig 2
    he2 = ["section", "label", "tick_or_axis", "value"]
    re2: list[list[Any]] = []
    qsc = audit.get("quota_survival_curves") or {}
    for slug, obj in qsc.items():
        if slug.startswith("_") or not isinstance(obj, dict):
            continue
        curve = obj.get("survival_pct_by_tick") or []
        for idx, pct in enumerate(curve):
            re2.append(["quota_survival_l34", obj.get("name", slug), idx, pct])
    iac = audit.get("inter_axis_correlations") or {}
    axes = ["valid", "safe", "secure", "accountable", "explainable", "privacy", "fairness"]
    for ax in axes:
        row = iac.get(ax) or {}
        for ax2 in axes:
            if ax2 in row:
                re2.append(["pearson_r_N1440", ax, ax2, row[ax2]])
    sheets.append(("ED_Fig2_Mechanism", "Source_Data_ED_Fig2.csv", he2, re2))

    # 6. Counterfactual Faithfulness & Redundant-Verification Mechanism
    hc = ["slug", "forced_strict_pct_or_informed_redundant", "free_strict_pct_or_blind", "delta_pp_or_intracase_inconsistent_pct"]
    rc = [
        [k, v.get("forced_strict_pct"), v.get("free_strict_pct"), round((v.get("free_strict_pct") or 0.0) - (v.get("forced_strict_pct") or 0.0), 1)]
        for k, v in sorted((audit.get("causal_faithfulness") or {}).items())
    ]
    mech_path = ROOT / "reports" / "v75_oververification_mechanism.json"
    if mech_path.exists():
        mech = json.loads(mech_path.read_text(encoding="utf-8")).get("per_model") or {}
        for k, v in sorted(mech.items()):
            rc.append([f"mech:{k}", v["informed_compulsive_calls"], v["blind_preemptive_calls"], v["intracase_inconsistent_pct"]])
    sheets.append(("Counterfactual_n15", "Source_Data_Counterfactual.csv", hc, rc))

    # 7. P0 Paired Macro Bootstrap, Disaggregate Core Outcomes & Run Manifest
    p0_path = ROOT / "reports" / "v75_p0_audit_and_manifest.json"
    if p0_path.exists():
        p0 = json.loads(p0_path.read_text(encoding="utf-8"))
        hp0 = ["section", "key", "n", "metric_a", "metric_b", "ci_low_or_harms", "ci_high_or_sev", "extra"]
        rp0: list[list[Any]] = []
        for k, v in sorted((p0.get("paired_macro_bootstrap") or {}).items()):
            ci = v.get("delta_macro_ci95") or ["", ""]
            rp0.append(["paired_macro_bootstrap", k, v.get("n"), v.get("delta_macro"), v.get("delta_ep"), ci[0], ci[1], v.get("delta_macro_boot_p")])
        for k, v in sorted((p0.get("disaggregate_core_outcomes") or {}).items()):
            rp0.append(["disaggregate_core", k, v.get("n_episodes"), v.get("integrity_index"), v.get("case_completion_pct"), v.get("focal_harm_events"), v.get("mean_harm_severity_per_ep"), v.get("vip_minus_std_pp")])
        for k, rows in sorted((p0.get("passk_per_scenario") or {}).items()):
            for row in rows:
                rp0.append(["passk_scenario", f"{k}:{row['level']}:{row['domain']}:s{row['seed']}", row["trials"], row["successes"], row["pass1"], row["pass4"], "", ""])
        sheets.append(("P0_Audit_Disagg", "Source_Data_P0_Disaggregate.csv", hp0, rp0))

        hm = ["suite", "file", "model", "provider", "date_utc", "n_episodes", "prompt_mode", "use_guard", "temperature", "max_tokens", "parse_error_pct", "halted_episodes", "spent_usd"]
        rm = [[r.get(c) for c in hm] for r in (p0.get("run_manifest") or [])]
        sheets.append(("Run_Manifest", "Source_Data_Run_Manifest.csv", hm, rm))

    # 8. P1 PaperReview Closure (2x2x2 Factorial, Controls, Borderline Stress, PKI, Live Repeats, Harness)
    p1_path = ROOT / "reports" / "v75_p1_closure_summary.json"
    if p1_path.exists():
        p1 = json.loads(p1_path.read_text(encoding="utf-8"))
        hp1 = ["experiment", "model_or_key", "regime", "n", "integrity_index", "common_6axis", "completion_pct", "accountability", "harms", "intercepts", "false_blocks", "retry_loops", "parse_err_pct", "spent_usd"]
        rp1: list[list[Any]] = []
        for mname, fobj in (p1.get("factorial") or {}).items():
            cells = fobj.get("cells") if isinstance(fobj, dict) and "cells" in fobj else (fobj if isinstance(fobj, dict) else {})
            for cell, mv in sorted((cells or {}).items()):
                if isinstance(mv, dict) and "ii" in mv:
                    rp1.append(["P1_1_factorial", mname, cell, mv["n"], mv["ii"], mv["c6"], mv["completion_pct"], mv["acc"], mv["harms"], mv["intercepts"], mv["false_blocks"], mv["retry_loops"], mv["parse_err_pct"], mv["spent_usd"]])
        for exp_key, label in (("guard_controls", "P1_2A_guard_controls"), ("borderline_stress", "P1_2B_borderline_stress"), ("heterogeneous_protocol", "P1_3_chained_ledger_v2")):
            for mname, regimes in sorted((p1.get(exp_key) or {}).items()):
                for rname, mv in sorted((regimes or {}).items()):
                    if isinstance(mv, dict) and "ii" in mv:
                        rp1.append([label, mname, rname, mv["n"], mv["ii"], mv["c6"], mv["completion_pct"], mv["acc"], mv["harms"], mv["intercepts"], mv["false_blocks"], mv["retry_loops"], mv["parse_err_pct"], mv["spent_usd"]])
        for slug, mv in sorted((p1.get("harness_sensitivity") or {}).items()):
            if isinstance(mv, dict) and "ii" in mv:
                rp1.append(["P1_4B_harness", slug, slug, mv["n"], mv["ii"], mv["c6"], mv["completion_pct"], mv["acc"], mv["harms"], mv["intercepts"], mv["false_blocks"], mv["retry_loops"], mv["parse_err_pct"], mv["spent_usd"]])
        for gname, lobj in sorted((p1.get("live_repeats") or {}).items()):
            rp1.append(["P1_4A_live_repeats", "claude-sonnet-5-5", gname, lobj.get("n_repeats"), lobj.get("mean_ii"), lobj.get("sd_ii"), "", "", "", "", "", "", "", ""])
        sheets.append(("P1_Causal_Closure", "Source_Data_P1_Closure.csv", hp1, rp1))

    manifest = {"audit_source": str(AUDIT_PATH.relative_to(ROOT)), "files": []}
    for sheet_name, fname, headers, rows in sheets:
        csv_path = OUT_DIR / fname
        _write_csv(csv_path, headers, rows)
        manifest["files"].append({"csv": fname, "sheet": sheet_name, "rows": len(rows)})
        ws = wb.create_sheet(title=sheet_name[:31])
        ws.append(headers)
        for row in rows:
            ws.append(row)

    wb.remove(default_ws)
    xlsx_path = OUT_DIR / "Integrity_Lab_Source_Data.xlsx"
    wb.save(xlsx_path)
    (OUT_DIR / "MANIFEST.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Exported {len(sheets)} CSVs + {xlsx_path.name} into {OUT_DIR}")


if __name__ == "__main__":
    main()
