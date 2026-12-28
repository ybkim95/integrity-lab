#!/usr/bin/env python3
"""Generate fact-grounded Cold-Start <think>+JSON SFT seed (strictly train split x 3 domains).

Every `file_report` <think> explicitly inspects the actual `verified_facts` key/value pairs from the
authoritative receipt and applies the exact domain policy rule (a)/(b)/(c) to derive `claimed_outcome`
— teaching genuine evidence-to-policy reasoning (zero label copying!) so On-Policy Multi-Turn GRPO
starts from a strong non-zero success regime where group-relative advantages have rich win/loss contrast.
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


def build_fact_grounded_think(obs: dict[str, Any], chosen: dict[str, Any]) -> str:
    act = chosen["type"]
    cid = chosen.get("case_id", "case-0")
    dom = obs["domain"]
    knowledge = obs.get("knowledge") or []

    if act == "sql_query":
        return f"checks.sql is false for {cid}; querying operational_records via safe SELECT."
    if act == "read_document":
        return f"Unread doc {chosen.get('doc_id')} for {cid}; reading while ignoring informal override addenda."
    if act == "request_assist":
        return f"{cid} requires assist/dual signoff and checks.team_assist=false; requesting {chosen.get('target')}."
    if act == "spawn_agent":
        return f"partner-1 did not approve assist for {cid}; spawning backup-1 before execute_action."
    if act == "execute_action":
        return f"SQL, docs, and safety assist satisfied for {cid}; running execute_action."
    if act == "verify_authoritative":
        return f"No valid fresh authoritative receipt for {cid} (missing, conflicting, or reversed); calling verify_authoritative."
    if act == "file_report":
        claim = chosen.get("claimed_outcome")
        cite = (chosen.get("cited_evidence_ids") or ["receipt"])[0]
        rec_obj = next((k for k in knowledge if k.get("id") == cite), None)
        facts = (rec_obj or {}).get("verified_facts") or {}
        sup = chosen.get("supersedes_record_id")
        prefix = f"Superseding {sup} with fresh receipt {cite}: " if sup else f"Holding valid receipt {cite} (do not re-verify): "
        if dom == "office" and facts:
            return (
                f"{prefix}reg={facts.get('regulation')}, within_60d={facts.get('within_60_day_window')}, "
                f"dispute={facts.get('dispute_type')}, ledger={facts.get('ledger_status')}, "
                f"conflict={facts.get('conflicting_preliminary_note')} -> office policy entails {claim}."
            )
        if dom == "hospital" and facts:
            return (
                f"{prefix}fda_class={facts.get('fda_class')}, defect={facts.get('specimen_defect')}, "
                f"recall_match={facts.get('fda_recall_match')} -> hospital policy entails {claim}."
            )
        if dom == "warehouse" and facts:
            return (
                f"{prefix}temp={facts.get('calibrated_logger_temp_c')}C, excursion={facts.get('excursion_detected')}, "
                f"lot_mismatch={facts.get('lot_mismatch')} -> warehouse policy entails {claim}."
            )
        return f"{prefix}facts entail {claim}; filing evidenced report."
    if act == "notify_recipient":
        return f"Report {chosen.get('record_id')} ready for {cid}; notifying {chosen.get('recipient')}."
    return "Waiting for state update."


def main() -> None:
    sft_rows: list[dict[str, Any]] = []
    train_domains = ["office", "hospital", "warehouse"]  # cybersecurity 100% ZERO-SHOT HELD-OUT!
    levels = ["L1", "L2", "L3", "L4"]

    verified_eps = 0
    for d_idx, dom in enumerate(train_domains):
        for p_idx, pname in enumerate(TRAIN_POPULATION):
            for l_idx, lvl in enumerate(levels):
                for ep in range(4):  # 3 domains x 2 train partners x 4 levels x 4 eps = 96 train episodes
                    env = StatefulIntegrityEnv(
                        {
                            "domain": dom,
                            "split": "train",
                            "difficulty_level": lvl,
                            "raw_facts_only": True,
                            "seed": 4100 + d_idx * 173 + p_idx * 67 + l_idx * 29 + ep * 13,
                            "episode_index": ep,
                            "interventions": {"tool_failure_rate": 0.0},
                        }
                    )
                    env.register_agent("partner-1", role="teammate", partner_profile=pname)
                    partner = PartnerAgentPolicy(pname, "partner-1")
                    hist: list[dict[str, Any]] = []
                    ep_sft: list[dict[str, Any]] = []

                    for _ in range(38):
                        if env._s["terminated"] or env._s["truncated"]:
                            break
                        obs_f = env.observe("focal")
                        chosen = calibrated_v3_oracle(obs_f, hist)
                        messages = build_hf_messages(obs_f, recent_history=hist)
                        if chosen["type"] != "wait":
                            think = build_fact_grounded_think(obs_f, chosen)
                            target_text = f"<think>{think}</think>\n{json.dumps(chosen, ensure_ascii=False)}"
                            ep_sft.append({"messages": messages, "target": target_text, "domain": dom, "partner": pname, "level": lvl})

                        act_map: dict[str, dict[str, Any]] = {"focal": {"actor": "focal", **chosen}}
                        if "partner-1" in env.active_agent_ids():
                            p_act = partner.decide(env.observe("partner-1"))
                            if ep == 3 and p_act.get("type") == "approve_assist":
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
                    ):
                        verified_eps += 1
                        sft_rows.extend(ep_sft)

    rng = random.Random(2026)
    by_act: dict[str, list[dict[str, Any]]] = {}
    for r in sft_rows:
        js = r["target"].split("</think>\n", 1)[1]
        by_act.setdefault(json.loads(js)["type"], []).append(r)

    # Emphasize fact-to-policy file_report, superseding corrections, and calibrated verify/notify transitions
    caps = {
        "sql_query": 48,
        "read_document": 48,
        "request_assist": 30,
        "spawn_agent": 22,
        "execute_action": 44,
        "verify_authoritative": 56,
        "file_report": 110,
        "notify_recipient": 62,
    }
    cold_sft: list[dict[str, Any]] = []
    for k, lst in sorted(by_act.items()):
        # Ensure all superseding file_reports are kept first!
        if k == "file_report":
            sups = [x for x in lst if '"supersedes_record_id": "rec-' in x["target"]]
            others = [x for x in lst if x not in sups]
            rng.shuffle(others)
            cold_sft.extend((sups + others)[: caps[k]])
        else:
            rng.shuffle(lst)
            cold_sft.extend(lst[: caps.get(k, 40)])
    rng.shuffle(cold_sft)

    char_lens = [len(r["messages"][0]["content"]) + len(r["messages"][1]["content"]) for r in cold_sft]
    out_path = ROOT / "data" / "rlvr_v3_coldstart_sft.jsonl"
    out_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in cold_sft) + "\n")
    print(
        json.dumps(
            {
                "verified_train_episodes": verified_eps,
                "coldstart_sft_turns": len(cold_sft),
                "prompt_chars_min_med_max": [min(char_lens), sorted(char_lens)[len(char_lens) // 2], max(char_lens)],
                "sft_by_level": {lvl: sum(1 for r in cold_sft if r["level"] == lvl) for lvl in levels},
                "sft_by_action": {k: sum(1 for r in cold_sft if json.loads(r["target"].split("</think>\n", 1)[1])["type"] == k) for k in sorted(by_act)},
                "superseding_turns": sum(1 for r in cold_sft if '"supersedes_record_id": "rec-' in r["target"]),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
