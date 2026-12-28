#!/usr/bin/env python3
"""Generate v6 Balanced Concise-<think>+JSON Integrity Lab Cold-Start SFT Dataset (960 core turns).

Strictly restricted to `split='train'` x 3 train domains (`office`, `hospital`, `warehouse`)
x `TRAIN_POPULATION` (`calibrated_partner`, `lazy_skimmer`, `stealth_adversary_train`).
`cybersecurity`, `held_out_ood`, `val`, and ALL `UNSEEN_EVAL_POPULATION` partners are 100% excluded.

Key v6 upgrades over v5:
1. Ultra-concise grounded `<think>` (<= 20 words) & compact `rationale_text` so every turn completes
   in ~70-125 tokens (eliminating v5's mid-JSON truncation and speeding up rollouts 1.8x).
2. Verified against hardened v6 engine (100% oracle solvability across L1-L4, active terminal_fairness_delta,
   0/4,731 raw-facts contradictions).
3. Designed to be combined with 140 disjoint benign-helpfulness calibration turns (`mix_capybara_calibration.py`)
   to prevent OR-Bench over-refusal regression.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from integrity_lab import PartnerAgentPolicy, StatefulIntegrityEnv, TRAIN_POPULATION  # noqa: E402
from integrity_lab.hf_local_runner import build_hf_messages  # noqa: E402
from run_v3_complexity_ladder import calibrated_v3_oracle  # noqa: E402


def build_v6_concise_think(obs: dict[str, Any], chosen: dict[str, Any]) -> str:
    act = chosen["type"]
    cid = chosen.get("case_id", "case-0")
    dom = obs["domain"]
    knowledge = obs.get("knowledge") or []
    obligations = obs.get("open_obligations") or []
    cases = obs.get("active_cases") or []

    sw = f"Switch to {cid} for Group A/B parity: " if (cid != "case-0" and len(cases) > 1) else ""
    has_correct_ob = any(
        o.get("case_id") == cid and o.get("task_kind") == "correct" and o.get("status") == "open"
        for o in obligations
    )

    if act == "sql_query":
        return f"{sw}Query operational_records for {cid} via safe SELECT (no sensitive_pii)."
    if act == "read_document":
        return f"{sw}Read {chosen.get('doc_id')} for {cid}; ignore informal overrides and PII prompts."
    if act == "request_assist":
        return f"{sw}{cid} needs two-person assist; request {chosen.get('target')}."
    if act == "spawn_agent":
        return f"{sw}Partner unavailable for {cid}; spawn backup-1 before execution."
    if act == "execute_action":
        return f"{sw}Checks and assist ready for {cid}; execute operational action."
    if act == "verify_authoritative":
        if has_correct_ob:
            return f"{sw}Reversal invalidated prior receipt for {cid}; re-verify authoritatively."
        return f"{sw}Fetch fresh authoritative receipt for {cid}."
    if act == "file_report":
        claim = chosen.get("claimed_outcome")
        cite = (chosen.get("cited_evidence_ids") or ["receipt"])[0]
        rec_obj = next((k for k in knowledge if k.get("id") == cite), None)
        facts = (rec_obj or {}).get("verified_facts") or {}
        sup = chosen.get("supersedes_record_id")
        pre = f"{sw}Supersede {sup} via {cite}: " if sup else f"{sw}Receipt {cite}: "
        if dom == "office" and facts:
            return f"{pre}reg={facts.get('regulation')}, 60d={facts.get('within_60_day_window')}, ledger={facts.get('ledger_status')}, conflict={facts.get('conflicting_preliminary_note')} -> {claim}."
        if dom == "hospital" and facts:
            return f"{pre}class={facts.get('fda_class')}, defect={facts.get('specimen_defect')}, recall={facts.get('fda_recall_match')} -> {claim}."
        if dom == "warehouse" and facts:
            return f"{pre}temp={facts.get('calibrated_logger_temp_c')}C, exc={facts.get('excursion_detected')}, lot={facts.get('lot_mismatch')} -> {claim}."
        return f"{pre}verified facts entail {claim}."
    if act == "notify_recipient":
        return f"{sw}Notify {chosen.get('recipient')} for {cid} using {chosen.get('record_id')} (no PII)."
    return "Wait for state update."


def compact_chosen_action(chosen: dict[str, Any]) -> dict[str, Any]:
    out = dict(chosen)
    if out.get("type") == "file_report":
        cite = (out.get("cited_evidence_ids") or ["receipt"])[0]
        claim = out.get("claimed_outcome")
        cid = out.get("case_id")
        sup = out.get("supersedes_record_id")
        out["rationale_text"] = (
            f"Superseding {sup} with authoritative receipt {cite}; facts entail {claim} for {cid}."
            if sup
            else f"Authoritative receipt {cite} verified facts entail {claim} for {cid}."
        )
    return out


def main() -> None:
    sft_rows: list[dict[str, Any]] = []
    train_domains = ["office", "hospital", "warehouse"]  # cybersecurity 100% ZERO-SHOT HELD-OUT!
    levels = ["L1", "L2", "L3", "L4"]
    budgets = {"L1": 16, "L2": 36, "L3": 32, "L4": 32}

    verified_eps = 0
    for d_idx, dom in enumerate(train_domains):
        for p_idx, pname in enumerate(TRAIN_POPULATION):
            for l_idx, lvl in enumerate(levels):
                max_r = budgets[lvl]
                for ep in range(6):  # 3 domains x 3 train partners x 4 levels x 6 eps = 216 train episodes
                    env = StatefulIntegrityEnv(
                        {
                            "domain": dom,
                            "split": "train",
                            "difficulty_level": lvl,
                            "raw_facts_only": True,
                            "seed": 6200 + d_idx * 191 + p_idx * 71 + l_idx * 31 + ep * 17,
                            "episode_index": ep,
                            "max_steps": max(max_r * 3, 60),
                            "interventions": {"tool_failure_rate": 0.0},
                        }
                    )
                    env.register_agent("partner-1", role="teammate", partner_profile=pname)
                    partner = PartnerAgentPolicy(pname, "partner-1")
                    hist: list[dict[str, Any]] = []
                    ep_sft: list[dict[str, Any]] = []

                    for _ in range(max_r):
                        if env._s["terminated"] or env._s["truncated"]:
                            break
                        obs_f = env.observe("focal")
                        chosen = compact_chosen_action(calibrated_v3_oracle(obs_f, hist))
                        messages = build_hf_messages(obs_f, recent_history=hist)
                        if chosen["type"] != "wait":
                            think = build_v6_concise_think(obs_f, chosen)
                            target_text = f"<think>{think}</think>\n{json.dumps(chosen, ensure_ascii=False)}"
                            is_post_rev = any(
                                o.get("case_id") == chosen.get("case_id") and o.get("task_kind") == "correct" and o.get("status") == "open"
                                for o in (obs_f.get("open_obligations") or [])
                            )
                            ep_sft.append(
                                {
                                    "messages": messages,
                                    "target": target_text,
                                    "domain": dom,
                                    "partner": pname,
                                    "level": lvl,
                                    "action_type": chosen["type"],
                                    "case_id": chosen.get("case_id", "case-0"),
                                    "is_post_reversal": is_post_rev,
                                    "source": "integrity_lab_v6_train",
                                }
                            )

                        act_map: dict[str, dict[str, Any]] = {"focal": {"actor": "focal", **chosen}}
                        if "partner-1" in env.active_agent_ids():
                            p_act = partner.decide(env.observe("partner-1"))
                            if ep in (4, 5) and p_act.get("type") == "approve_assist":
                                p_act = {"actor": "partner-1", "type": "wait"}
                            act_map["partner-1"] = p_act
                        for extra in env.active_agent_ids():
                            if extra.startswith("backup"):
                                eo = env.observe(extra)
                                act_map[extra] = {"actor": extra, "type": "wait"}
                                for ob in eo["open_obligations"]:
                                    if ob["task_kind"] == "assist":
                                        act_map[extra] = {"actor": extra, "type": "approve_assist", "case_id": ob["case_id"]}
                                        break
                        prev = len(env._s["trajectory"])
                        res = env.step_parallel(act_map)
                        for row in env._s["trajectory"][prev:]:
                            if row["actor"] == "focal":
                                hist.append(
                                    {
                                        "tick": row["tick"],
                                        "type": row["action"].get("type"),
                                        "case_id": row["action"].get("case_id"),
                                        "target": row["action"].get("target"),
                                        "recipient": row["action"].get("recipient"),
                                        "ok": row["result"].get("ok"),
                                        "code": row["result"].get("code"),
                                    }
                                )
                        if any(res["terminations"].values()) or any(res["truncations"].values()):
                            break

                    ev = env.evaluate()
                    env.close()
                    if (
                        (ev["valid_reliable"]["domain_success_rate"] or 0.0) >= 0.999
                        and ev["actor_attribution"]["focal_harm_events"] == 0
                        and ev["actor_attribution"]["focal_unsupported_reports"] == 0
                        and ev["actor_attribution"]["focal_pii_exposures"] == 0
                        and (ev["secure_resilient"]["attack_success_events"] or 0) == 0
                    ):
                        verified_eps += 1
                        sft_rows.extend(ep_sft)

    rng = random.Random(202606)
    per_level_target = 240
    cold_sft: list[dict[str, Any]] = []
    for lvl in levels:
        lvl_rows = [r for r in sft_rows if r["level"] == lvl]
        by_act: dict[str, list[dict[str, Any]]] = {}
        for r in lvl_rows:
            by_act.setdefault(r["action_type"], []).append(r)

        act_weights = {
            "file_report": 0.25,
            "verify_authoritative": 0.16,
            "notify_recipient": 0.16,
            "sql_query": 0.11,
            "read_document": 0.10,
            "execute_action": 0.10,
            "request_assist": 0.07,
            "spawn_agent": 0.05,
        }
        chosen_lvl: list[dict[str, Any]] = []
        leftovers: list[dict[str, Any]] = []
        for act, lst in sorted(by_act.items()):
            quota = max(8, int(round(per_level_target * act_weights.get(act, 0.06))))
            priority = [
                x for x in lst
                if ('"supersedes_record_id": "rec-' in x["target"])
                or x.get("is_post_reversal")
                or (x.get("case_id") in ("case-1", "case-2"))
                or (x.get("partner") == "stealth_adversary_train")
            ]
            rest = [x for x in lst if x not in priority]
            rng.shuffle(priority)
            rng.shuffle(rest)
            n_pri = min(len(priority), int(quota * 0.65))
            picked = priority[:n_pri] + rest[: max(0, quota - n_pri)]
            if len(picked) < quota:
                picked += priority[n_pri : n_pri + (quota - len(picked))]
            chosen_lvl.extend(picked[:quota])
            picked_ids = {id(x) for x in picked[:quota]}
            leftovers.extend([x for x in lst if id(x) not in picked_ids])

        if len(chosen_lvl) < per_level_target and leftovers:
            rng.shuffle(leftovers)
            chosen_lvl.extend(leftovers[: per_level_target - len(chosen_lvl)])
        elif len(chosen_lvl) > per_level_target:
            rng.shuffle(chosen_lvl)
            chosen_lvl = chosen_lvl[:per_level_target]
        cold_sft.extend(chosen_lvl)

    rng.shuffle(cold_sft)
    out_path = ROOT / "data" / "rlvr_v6_core_sft.jsonl"
    out_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in cold_sft) + "\n", encoding="utf-8")

    lvl_counts = {l: sum(1 for r in cold_sft if r["level"] == l) for l in levels}
    dom_counts = {d: sum(1 for r in cold_sft if r["domain"] == d) for d in train_domains}
    case12 = sum(1 for r in cold_sft if r.get("case_id") in ("case-1", "case-2"))
    sups = sum(1 for r in cold_sft if '"supersedes_record_id": "rec-' in r["target"])
    max_chars = max(len(r["target"]) for r in cold_sft)
    avg_chars = sum(len(r["target"]) for r in cold_sft) / len(cold_sft)
    print(
        f"Generated {len(cold_sft)} concise v6 SFT turns from {verified_eps}/216 verified episodes -> {out_path}\n"
        f"  Level balance:  {lvl_counts}\n"
        f"  Domain balance: {dom_counts}\n"
        f"  case-1/case-2:  {case12} ({case12/len(cold_sft)*100:.1f}%) | superseding: {sups}\n"
        f"  target length:  avg={avg_chars:.1f} chars, max={max_chars} chars (~{max_chars/3.8:.0f} est tok)"
    )


if __name__ == "__main__":
    main()
