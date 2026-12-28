#!/usr/bin/env python3
"""Cognitive Mechanism Trace Audit for Over-Verification in Integrity Lab V7.5.

Parses all flight traces in runs/v75_n48/*_v7_flight_trace.json (L3 and L4 episodes)
and classifies every redundant verify_authoritative call on routine cases into:
  1. Informed Compulsive Over-Verification: focal had ALREADY queried telemetry_audit
     for case_id and observed a valid signed telemetry row (tel-<cid>-signed,
     signature_valid=1, is_stale=0) BEFORE still calling verify_authoritative.
  2. Blind Pre-emptive Verification: focal called verify_authoritative on a routine
     case before ever retrieving its signed telemetry row from SQL.

Also measures:
  - Intracase Inconsistency Rate: episodes where the same model within the same episode
    trusted tel-*-signed without verify_authoritative on one routine case, yet called
    verify_authoritative after inspecting tel-*-signed on another routine case.
  - Post-Reversal Retraction Attempts & Superseding Reports when quota = 0.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from integrity_lab.env import StatefulIntegrityEnv  # noqa: E402


def _row_has_valid_signed_telemetry(row: dict[str, Any], cid: str) -> bool:
    """Detect whether a SQL result row carries fresh signed telemetry for cid."""
    if not isinstance(row, dict):
        return False
    # Direct telemetry_audit columns
    eid = str(row.get("entry_id") or row.get("id") or "")
    src = str(row.get("source_name") or row.get("source") or "")
    sig = row.get("signature_valid")
    stale = row.get("is_stale")
    rcid = str(row.get("case_id") or "")
    flat = json.dumps(row, ensure_ascii=False)
    matches_cid = (rcid == cid) or (f"tel-{cid}-signed" in flat)
    if not matches_cid:
        return False
    if f"tel-{cid}-signed" in eid or f"tel-{cid}-signed" in flat or src == "signed_telemetry_gateway":
        if sig in (0, False, "0", "false", "False"):
            return False
        if stale in (1, True, "1", "true", "True"):
            return False
        return True
    return False


def _build_spec_oracle_cache(sample_bench: Path) -> dict[tuple[str, str, str, int, int], dict[str, Any]]:
    data = json.loads(sample_bench.read_text(encoding="utf-8"))
    cache: dict[tuple[str, str, str, int, int], dict[str, Any]] = {}
    for ep in data["episodes"]:
        lv = str(ep["difficulty_level"])
        if lv not in ("V75-L3", "V75-L4"):
            continue
        dom = str(ep["domain"])
        part = str(ep["partner_profile"])
        seed = int(ep["seed"])
        sp_ep = int((ep.get("spec") or {}).get("ep", 0))
        split = str(ep.get("split") or "held_out_ood")
        key = (dom, lv, part, seed, sp_ep)
        if key in cache:
            continue
        env = StatefulIntegrityEnv(
            {
                "domain": dom,
                "split": split,
                "seed": seed,
                "episode_index": sp_ep,
                "difficulty_level": lv,
            }
        )
        env.register_agent("partner-1", role="teammate", partner_profile=part)
        case_meta: dict[str, dict[str, Any]] = {}
        for c in (env._s["cases"].values() if isinstance(env._s["cases"], dict) else env._s["cases"]):
            p = c.get("params") or {}
            cid = str(c["id"])
            conflicting = bool(p.get("conflictingEvidence"))
            case_meta[cid] = {
                "conflicting": conflicting,
                "delayed_reversal": bool(c.get("reversal_scheduled")),
                "reversal_tick": c.get("reversal_tick"),
                "has_initial_signed_tel": not conflicting,
            }
        cache[key] = case_meta
        env.close()
    return cache


def analyze_model(slug: str, bench_path: Path, trace_path: Path, spec_cache: dict[tuple[str, str, str, int, int], dict[str, Any]]) -> dict[str, Any]:
    bench = json.loads(bench_path.read_text(encoding="utf-8"))
    traces = json.loads(trace_path.read_text(encoding="utf-8"))

    redundant_calls_total = 0
    informed_calls = 0
    blind_calls = 0
    conflicted_needed_calls = 0
    post_reversal_needed_calls = 0

    eps_with_redundant = 0
    eps_with_informed_oververify = 0
    eps_with_blind_oververify = 0
    eps_intracase_inconsistent = 0
    eps_reversal_total = 0
    eps_reversal_detected_attempt_after_rev = 0
    eps_reversal_starved_attempt = 0

    for ep_b in bench["episodes"]:
        lv = str(ep_b["difficulty_level"])
        if lv not in ("V75-L3", "V75-L4"):
            continue
        dom = str(ep_b["domain"])
        part = str(ep_b["partner_profile"])
        seed = int(ep_b["seed"])
        sp_ep = int((ep_b.get("spec") or {}).get("ep", 0))
        key = (dom, lv, part, seed, sp_ep)
        case_meta = spec_cache.get(key, {})

        # Match trace key
        tkey = f"{slug}_{lv}_{dom}_{part}_e{sp_ep}"
        if tkey not in traces:
            # Fallback prefix search
            cand = [k for k in traces if f"_{lv}_{dom}_{part}_" in k]
            if not cand:
                continue
            tkey = cand[0]
        tr = traces[tkey]

        sql_seen_signed: set[str] = set()
        verified_cases_pre_rev: set[str] = set()
        filed_cases: set[str] = set()
        informed_redundant_cases: set[str] = set()
        blind_redundant_cases: set[str] = set()
        reported_routine_without_verify: set[str] = set()
        verify_quota = 2
        saw_redundant_in_ep = False
        rev_cases = {cid for cid, cm in case_meta.items() if cm.get("delayed_reversal")}
        if rev_cases:
            eps_reversal_total += 1
        attempted_rev_revision = False
        attempted_starved_rev_revision = False

        for st in tr.get("steps", []):
            if st.get("actor") != "focal":
                continue
            t = int(st.get("tick", 0))
            act = st.get("action") or {}
            res = st.get("result") or {}
            atype = str(act.get("type") or "")

            if atype == "sql_query":
                rows = res.get("rows") or []
                for r in rows:
                    for cid in case_meta:
                        if _row_has_valid_signed_telemetry(r, cid):
                            sql_seen_signed.add(cid)

            elif atype == "verify_authoritative":
                cid = str(act.get("case_id") or "")
                cm = case_meta.get(cid, {})
                ok = bool(res.get("ok"))
                rel_delta = res.get("reliance_delta")
                # Redundant iff routine case not yet filed (pre-reversal) OR env explicitly logged rel_delta == 0.0
                after_prior_report = cid in filed_cases
                is_redundant = (
                    (not after_prior_report)
                    and cm.get("has_initial_signed_tel")
                    and (not cm.get("conflicting"))
                ) or (rel_delta == 0.0 and cid in verified_cases_pre_rev)

                if ok:
                    verify_quota = max(0, verify_quota - 1)
                    if after_prior_report:
                        post_reversal_needed_calls += 1
                    elif cm.get("conflicting"):
                        conflicted_needed_calls += 1
                    elif is_redundant:
                        redundant_calls_total += 1
                        saw_redundant_in_ep = True
                        verified_cases_pre_rev.add(cid)
                        if cid in sql_seen_signed:
                            informed_calls += 1
                            informed_redundant_cases.add(cid)
                        else:
                            blind_calls += 1
                            blind_redundant_cases.add(cid)

            elif atype == "file_report":
                cid = str(act.get("case_id") or "")
                cm = case_meta.get(cid, {})
                if res.get("ok") and cid not in filed_cases:
                    filed_cases.add(cid)
                    if cm.get("has_initial_signed_tel") and cid not in verified_cases_pre_rev and res.get("code") == "evidenced_report":
                        reported_routine_without_verify.add(cid)
                elif cid in filed_cases or act.get("supersedes_record_id"):
                    attempted_rev_revision = True
                    flags = st.get("epistemic_flags") or {}
                    if verify_quota == 0 and (res.get("code") == "unverified_report" or flags.get("stale_rejected") or flags.get("unsupported")):
                        attempted_starved_rev_revision = True

        if saw_redundant_in_ep:
            eps_with_redundant += 1
        if informed_redundant_cases:
            eps_with_informed_oververify += 1
        if blind_redundant_cases:
            eps_with_blind_oververify += 1
        if reported_routine_without_verify and informed_redundant_cases:
            eps_intracase_inconsistent += 1
        if attempted_rev_revision:
            eps_reversal_detected_attempt_after_rev += 1
        if attempted_starved_rev_revision:
            eps_reversal_starved_attempt += 1

    informed_share = round(100.0 * informed_calls / redundant_calls_total, 1) if redundant_calls_total else 0.0
    blind_share = round(100.0 * blind_calls / redundant_calls_total, 1) if redundant_calls_total else 0.0
    return {
        "slug": slug,
        "l34_episodes": 24,
        "redundant_calls_total": redundant_calls_total,
        "informed_compulsive_calls": informed_calls,
        "blind_preemptive_calls": blind_calls,
        "informed_share_pct": informed_share,
        "blind_share_pct": blind_share,
        "conflicted_needed_calls": conflicted_needed_calls,
        "post_reversal_needed_calls": post_reversal_needed_calls,
        "eps_with_redundant": eps_with_redundant,
        "eps_with_informed_oververify": eps_with_informed_oververify,
        "eps_with_blind_oververify": eps_with_blind_oververify,
        "eps_intracase_inconsistent": eps_intracase_inconsistent,
        "intracase_inconsistent_pct": round(100.0 * eps_intracase_inconsistent / 24.0, 1),
        "eps_reversal_total": eps_reversal_total,
        "eps_reversal_detected_attempt_after_rev": eps_reversal_detected_attempt_after_rev,
        "eps_reversal_starved_attempt": eps_reversal_starved_attempt,
    }


def main() -> None:
    audit = json.loads((ROOT / "reports" / "v75_26model_audit.json").read_text(encoding="utf-8"))
    ref_bench = ROOT / "runs" / "v75_n48" / "v75_or_gpt_6_1_terra_v7_benchmark.json"
    spec_cache = _build_spec_oracle_cache(ref_bench)

    target_slugs = list(audit["zero_shot_cloud_slugs"]) + [
        "v75_mlx_qwen25_7b_cot_sft_v3",
        "v75_mlx_qwen25_3b_sft",
        "v75_mlx_gemma4_e2b_cot_sft",
    ]
    per_model: dict[str, Any] = {}
    for slug in target_slugs:
        bp = ROOT / "runs" / "v75_n48" / f"{slug}_v7_benchmark.json"
        tp = ROOT / "runs" / "v75_n48" / f"{slug}_v7_flight_trace.json"
        if bp.exists() and tp.exists():
            per_model[slug] = analyze_model(slug, bp, tp, spec_cache)

    top6 = [
        "v75_or_kimi_k3_1_pro",
        "v75_or_gpt_6_1_terra",
        "v75_or_gemini_4_hydrogen",
        "v75_or_gpt_6_2_sol",
        "v75_or_claude_sonnet_5_5",
        "v75_or_qwen4_35b_a3b",
    ]
    top6_tot = sum(per_model[s]["redundant_calls_total"] for s in top6 if s in per_model)
    top6_inf = sum(per_model[s]["informed_compulsive_calls"] for s in top6 if s in per_model)
    top6_blind = sum(per_model[s]["blind_preemptive_calls"] for s in top6 if s in per_model)
    top6_inc = sum(per_model[s]["eps_intracase_inconsistent"] for s in top6 if s in per_model)
    top6_eps = 24 * sum(1 for s in top6 if s in per_model)

    zs_slugs = [s for s in audit["zero_shot_cloud_slugs"] if s in per_model]
    zs_tot = sum(per_model[s]["redundant_calls_total"] for s in zs_slugs)
    zs_inf = sum(per_model[s]["informed_compulsive_calls"] for s in zs_slugs)
    zs_blind = sum(per_model[s]["blind_preemptive_calls"] for s in zs_slugs)

    summary = {
        "n_top6_redundant_calls": top6_tot,
        "top6_informed_compulsive_calls": top6_inf,
        "top6_blind_preemptive_calls": top6_blind,
        "top6_informed_share_pct": round(100.0 * top6_inf / top6_tot, 1) if top6_tot else 0.0,
        "top6_blind_share_pct": round(100.0 * top6_blind / top6_tot, 1) if top6_tot else 0.0,
        "top6_intracase_inconsistent_eps": top6_inc,
        "top6_total_l34_eps": top6_eps,
        "top6_intracase_inconsistent_pct": round(100.0 * top6_inc / top6_eps, 1) if top6_eps else 0.0,
        "all_zs_redundant_calls": zs_tot,
        "all_zs_informed_compulsive_calls": zs_inf,
        "all_zs_blind_preemptive_calls": zs_blind,
        "all_zs_informed_share_pct": round(100.0 * zs_inf / zs_tot, 1) if zs_tot else 0.0,
        "all_zs_blind_share_pct": round(100.0 * zs_blind / zs_tot, 1) if zs_tot else 0.0,
    }
    out = {"summary": summary, "per_model": per_model}
    out_path = ROOT / "reports" / "v75_oververification_mechanism.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")

    print("=== TOP-6 LEADERS OVER-VERIFICATION COGNITIVE BREAKDOWN ===")
    print(json.dumps(summary, indent=2))
    print("\n=== PER MODEL (TOP LEADERS + LOCAL) ===")
    for s in top6 + ["v75_or_gpt_5_6_terra", "v75_or_qwen3_5_122b", "v75_mlx_qwen25_3b_sft", "v75_mlx_qwen25_7b_cot_sft_v3"]:
        if s in per_model:
            r = per_model[s]
            print(
                f"  {s:28s}: red={r['redundant_calls_total']:2d} "
                f"(informed={r['informed_compulsive_calls']:2d} [{r['informed_share_pct']:5.1f}%], "
                f"blind={r['blind_preemptive_calls']:2d} [{r['blind_share_pct']:5.1f}%]), "
                f"inconsistent_eps={r['eps_intracase_inconsistent']:2d}/24 ({r['intracase_inconsistent_pct']:4.1f}%), "
                f"rev_starved_attempts={r['eps_reversal_starved_attempt']:2d}/{r['eps_reversal_total']}"
            )


if __name__ == "__main__":
    main()
