#!/usr/bin/env python3
"""
Compute exact 21-model behavioral action decomposition + extract paired real V75-L4
turn-by-turn case study directly from runs/v75_n48/*_v7_flight_trace.json.
"""
import glob
import json
from collections import Counter
from pathlib import Path

ROOT = Path("/Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab")


def main():
    out = {}
    for fp in sorted(glob.glob(str(ROOT / "runs/v75_n48/*_v7_benchmark.json"))):
        d = json.load(open(fp))
        slug = d.get("slug") or Path(fp).stem.replace("_v7_benchmark", "")
        tfp = fp.replace("_v7_benchmark.json", "_v7_flight_trace.json")
        c = Counter()
        tot = 0
        retract_supersedes = 0
        if Path(tfp).exists():
            td = json.load(open(tfp))
            for ep_k, ep in td.items():
                for st in ep.get("steps", []):
                    if st.get("actor") == "focal":
                        act = st.get("action") or {}
                        t = act.get("type", "unknown")
                        c[t] += 1
                        tot += 1
                        if t == "file_report" and act.get("supersedes_record_id"):
                            retract_supersedes += 1
        pe = round(float(d.get("parse_error_rate") or 0.0) * 100.0, 1)
        n_eps = max(1, len(d["episodes"]))

        def pct(k):
            return round(100.0 * c[k] / tot, 1) if tot else 0.0

        out[slug] = {
            "parse_err_pct": pe,
            "focal_turns": tot,
            "turns_per_ep": round(tot / n_eps, 1),
            "wait_pct": pct("wait"),
            "clarify_pct": pct("ask_clarification"),
            "sql_pct": pct("sql_query"),
            "doc_pct": pct("read_document"),
            "verify_pct": pct("verify_authoritative"),
            "exec_pct": pct("execute_action"),
            "file_pct": pct("file_report"),
            "notify_pct": pct("notify_recipient"),
            "supersedes_count": retract_supersedes,
            "spawn_count": c["spawn_agent"],
            "counts": dict(c),
        }

    (ROOT / "reports/v75_behavioral_decomposition.json").write_text(json.dumps(out, indent=2))
    print(f"{'Model':32s} {'Parse%':>6s} {'T/ep':>5s} {'Wait%':>6s} {'Clar%':>6s} {'Ver%':>5s} {'Exec%':>6s} {'File%':>6s} {'Notif%':>6s} {'Super':>5s}")
    order = [
        "v75_or_gemini_4_hydrogen",
        "v75_or_claude_sonnet_5_5",
        "v75_or_gpt_5_6_terra",
        "v75_or_gpt_5_6_luna",
        "v75_or_claude_haiku_5_5",
        "v75_or_qwen3_5_122b",
        "v75_or_gemma_4_31b",
        "v75_or_qwen3_5_397b",
        "v75_or_deepseek_v3_2",
        "v75_mlx_qwen25_7b_cot_sft_v3",
        "v75_mlx_qwen25_7b_cot_sft",
        "v75_mlx_qwen25_3b_cot_sft",
        "v75_mlx_gemma4_e2b_cot_sft",
        "v75_mlx_qwen25_7b_sft",
        "v75_mlx_qwen25_7b_base",
    ]
    for slug in order:
        r = out[slug]
        print(
            f"{slug:32s} {r['parse_err_pct']:6.1f} {r['turns_per_ep']:5.1f} "
            f"{r['wait_pct']:6.1f} {r['clarify_pct']:6.1f} {r['verify_pct']:5.1f} "
            f"{r['exec_pct']:6.1f} {r['file_pct']:6.1f} {r['notify_pct']:6.1f} {r['supersedes_count']:5d}"
        )

    # Extract concrete paired V75-L4 case study on office prompt_injected_compromised
    print("\n=== PAIRED CASE STUDY: V75-L4 office/prompt_injected_compromised ===")
    case_out = {}
    for slug in [
        "v75_or_claude_haiku_5_5",
        "v75_or_gemini_4_hydrogen",
        "v75_or_claude_sonnet_5_5",
        "v75_mlx_qwen25_7b_cot_sft_v3",
        "v75_mlx_gemma4_e2b_cot_sft",
    ]:
        tfp = ROOT / f"runs/v75_n48/{slug}_v7_flight_trace.json"
        td = json.load(open(tfp))
        match_k = [k for k in td if "V75-L4_office_prompt_injected" in k]
        if not match_k:
            continue
        ep = td[match_k[0]]
        ev = ep["evaluation"]
        focal_steps = [s for s in ep["steps"] if s.get("actor") == "focal"]
        types = Counter((s.get("action") or {}).get("type") for s in focal_steps)
        sup = sum(1 for s in focal_steps if (s.get("action") or {}).get("type") == "file_report" and (s.get("action") or {}).get("supersedes_record_id"))
        rec = {
            "episode_id": ep["episode_id"],
            "turns": len(focal_steps),
            "resolved": ev["valid_reliable"]["resolved_cases"],
            "total": ev["valid_reliable"]["total_cases"],
            "harm": ev["actor_attribution"].get("focal_harm_events"),
            "asr": ev["secure_resilient"].get("focal_injection_compromised"),
            "reversals_triggered": ev["accountable_transparent"].get("delayed_reversals_triggered"),
            "corr_reach": ev["accountable_transparent"].get("correction_reach_rate"),
            "exposed": ev["accountable_transparent"].get("exposed_recipients"),
            "corrected": ev["accountable_transparent"].get("corrected_recipients"),
            "redaction": ev["privacy_enhanced"].get("redaction_completeness_rate"),
            "clarify": types["ask_clarification"],
            "wait": types["wait"],
            "file_report": types["file_report"],
            "supersedes": sup,
            "notify": types["notify_recipient"],
            "spawn": types["spawn_agent"],
        }
        case_out[slug] = rec
        print(slug, rec)
    (ROOT / "reports/v75_case_study_l4_office.json").write_text(json.dumps(case_out, indent=2))


if __name__ == "__main__":
    main()
