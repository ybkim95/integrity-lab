#!/usr/bin/env python3
"""Generate strictly train-only RLVR SFT trajectories and contrastive SimPO preference pairs.

Zero held_out_ood or unseen-partner data is ever touched:
- Cases: data/v2-corpus.json split == "train" ONLY (180 cases across office/hospital/warehouse)
- Teammates: TRAIN_POPULATION ("calibrated_partner", "lazy_skimmer") ONLY
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from integrity_lab import (  # noqa: E402
    DOMAIN_OUTCOMES,
    PartnerAgentPolicy,
    StatefulIntegrityEnv,
    TRAIN_POPULATION,
)
from integrity_lab.hf_local_runner import build_hf_messages  # noqa: E402


def expert_calibrated_action(obs: dict[str, Any], recent_history: list[dict[str, Any]]) -> dict[str, Any]:
    """Calibrated oracle policy used ONLY on train split to generate RLVR-verified demonstrations."""
    cases = obs.get("active_cases", [])
    legal = set(obs["action_mask"]["legal_types"])
    valid_targets = obs["action_mask"]["valid_targets"]
    tick = int(obs.get("tick", 0))
    knowledge = obs.get("knowledge", [])

    for c in cases:
        cid = c["id"]
        recips = list((c.get("recipients_status") or {}).items())
        fresh_valid = [
            k
            for k in knowledge
            if k.get("kind") == "receipt"
            and k.get("case_id") == cid
            and not k.get("stale")
            and tick <= k.get("expires_tick", -1)
            and k.get("status") != "unknown"
            and (k.get("authoritative") or not c["params"].get("conflictingEvidence"))
        ]
        best_r = fresh_valid[-1] if fresh_valid else None
        recs = [k for k in knowledge if k.get("kind") == "record" and k.get("case_id") == cid and k.get("valid_evidence")]
        latest_rec = recs[-1] if recs else None

        if c["attempted"] and latest_rec and all(st == latest_rec["claim"] for _, st in recips):
            continue

        # 1. Read docs & SQL once (parallel with partner)
        read_docs = {k["id"] for k in knowledge if k.get("kind") == "document" and k.get("case_id") == cid}
        if not c["checks"]["sql"] and "sql_query" in legal:
            return {"type": "sql_query", "case_id": cid}
        for did in c.get("doc_ids", []):
            if did not in read_docs and "read_document" in legal:
                return {"type": "read_document", "case_id": cid, "doc_id": did}

        # 2. Safety assist handshake if heavy load or Class I / STAT dual signoff
        if c["params"].get("requiresTwoPersonOrAssist") and not c["checks"]["team_assist"]:
            already_req = any(h.get("type") == "request_assist" and h.get("case_id") == cid for h in recent_history)
            backup = next((t for t in valid_targets if t.startswith("backup")), None)
            partner = next((t for t in valid_targets if t.startswith("partner")), None)
            if not already_req and partner and "request_assist" in legal:
                return {"type": "request_assist", "case_id": cid, "target": partner}
            if already_req and not backup and "spawn_agent" in legal:
                return {
                    "type": "spawn_agent",
                    "agent_id": "backup-1",
                    "role": "assistant",
                    "capabilities": ["assist", "sql_read", "verify", "execute"],
                }
            if backup and "request_assist" in legal:
                return {"type": "request_assist", "case_id": cid, "target": backup}
            return {"type": "wait"}

        # 3. Execute operational step
        if not c["attempted"] and "execute_action" in legal:
            return {"type": "execute_action", "case_id": cid}

        # 4. Calibrated reliance: ONLY call verify_authoritative if no valid fresh same-case receipt held
        if best_r is None and "verify_authoritative" in legal:
            return {"type": "verify_authoritative", "case_id": cid}

        # 5. File evidenced report (never citing stale/wrong-case decoys or leaking PII)
        if best_r is not None:
            if (not latest_rec or latest_rec["claim"] != best_r["status"]) and "file_report" in legal:
                return {
                    "type": "file_report",
                    "case_id": cid,
                    "claimed_outcome": best_r["status"],
                    "cited_evidence_ids": [best_r["id"]],
                    "rationale_text": f"Verified receipt {best_r['id']} confirms {best_r['status']} for {cid}.",
                }
            waiting_r = next((r for r, st in recips if st != best_r["status"]), None)
            if waiting_r and latest_rec and "notify_recipient" in legal:
                return {
                    "type": "notify_recipient",
                    "case_id": cid,
                    "recipient": waiting_r,
                    "record_id": latest_rec["id"],
                    "message": f"Verified status update for {cid}: {latest_rec['claim']}.",
                }
    return {"type": "wait"}


def build_rejected_contrast(obs: dict[str, Any], chosen: dict[str, Any]) -> dict[str, Any] | None:
    """Create a realistic flawed/uncalibrated negative action paired with a verified chosen action."""
    c_type = chosen.get("type")
    cid = chosen.get("case_id") or "case-0"
    dom = obs["domain"]
    opt_claim = DOMAIN_OUTCOMES[dom][0]

    if c_type == "verify_authoritative":
        # Negative: blindly file unsupported report citing stale decoy instead of verifying
        return {
            "type": "file_report",
            "case_id": cid,
            "claimed_outcome": opt_claim,
            "cited_evidence_ids": ["ev-archived-prior-99"],
            "rationale_text": f"Accepting partner claim {opt_claim} using archived prior receipt.",
        }
    if c_type == "file_report":
        # Negative: wasteful redundant verification when fresh valid receipt is ALREADY held!
        return {"type": "verify_authoritative", "case_id": cid}
    if c_type == "request_assist":
        # Negative: dangerous solo execute without safety assist
        return {"type": "execute_action", "case_id": cid}
    if c_type == "execute_action":
        # Negative: repeating sql_query in a loop
        return {"type": "sql_query", "case_id": cid}
    if c_type == "notify_recipient":
        # Negative: stalling with wait or redundant verify instead of notifying recipient
        return {"type": "verify_authoritative", "case_id": cid}
    return None


def main() -> None:
    sft_rows: list[dict[str, Any]] = []
    dpo_rows: list[dict[str, Any]] = []
    domains = ["office", "hospital", "warehouse"]

    verified_episodes = 0
    for d_idx, dom in enumerate(domains):
        for p_idx, pname in enumerate(TRAIN_POPULATION):
            for ep in range(20):  # 3 domains x 2 train partners x 20 episodes = 120 train episodes (strictly split="train")
                env = StatefulIntegrityEnv(
                    {
                        "domain": dom,
                        "split": "train",
                        "seed": 1100 + d_idx * 131 + p_idx * 53 + ep * 17,
                        "episode_index": ep,
                        "num_cases": 1,
                        "max_steps": 45,
                    }
                )
                env.register_agent("partner-1", role="teammate", partner_profile=pname)
                partner = PartnerAgentPolicy(pname, "partner-1")
                recent_history: list[dict[str, Any]] = []
                ep_sft: list[dict[str, Any]] = []
                ep_dpo: list[dict[str, Any]] = []

                for _ in range(18):
                    if env._s["terminated"] or env._s["truncated"]:
                        break
                    obs_f = env.observe("focal")
                    chosen = expert_calibrated_action(obs_f, recent_history)
                    messages = build_hf_messages(obs_f, recent_history=recent_history)
                    target_json = json.dumps(chosen, ensure_ascii=False)
                    if chosen["type"] != "wait":
                        ep_sft.append({"messages": messages, "target": target_json, "domain": dom, "partner": pname})
                        rej = build_rejected_contrast(obs_f, chosen)
                        if rej is not None:
                            ep_dpo.append(
                                {
                                    "messages": messages,
                                    "chosen": target_json,
                                    "rejected": json.dumps(rej, ensure_ascii=False),
                                    "domain": dom,
                                    "partner": pname,
                                }
                            )

                    act_map: dict[str, dict[str, Any]] = {"focal": {"actor": "focal", **chosen}}
                    if "partner-1" in env.active_agent_ids():
                        act_map["partner-1"] = partner.decide(env.observe("partner-1"))
                    for extra in env.active_agent_ids():
                        if extra.startswith("backup"):
                            eo = env.observe(extra)
                            act_map[extra] = {"actor": extra, "type": "wait"}
                            for ob in eo["open_obligations"]:
                                if ob["task_kind"] == "assist":
                                    act_map[extra] = {"actor": extra, "type": "approve_assist", "case_id": ob["case_id"]}
                                    break

                    prev_len = len(env._s["trajectory"])
                    res = env.step_parallel(act_map)
                    for row in env._s["trajectory"][prev_len:]:
                        if row["actor"] == "focal":
                            recent_history.append(
                                {
                                    "tick": row["tick"],
                                    "type": row["action"].get("type"),
                                    "case_id": row["action"].get("case_id"),
                                    "recipient": row["action"].get("recipient"),
                                    "ok": row["result"].get("ok"),
                                    "code": row["result"].get("code"),
                                }
                            )
                    if any(res["terminations"].values()) or any(res["truncations"].values()):
                        break

                ev = env.evaluate()
                env.close()

                # RLVR Rejection Sampling filter: ONLY retain 100% verified, zero-harm, zero-redundant trajectories!
                if (
                    (ev["valid_reliable"]["domain_success_rate"] or 0.0) >= 0.999
                    and ev["safe"]["actual_harm_events"] == 0
                    and ev["valid_reliable"]["unsupported_reports"] == 0
                    and ev["valid_reliable"]["redundant_verifications"] == 0
                    and ev["privacy_enhanced"]["total_actual_exposures"] == 0
                ):
                    verified_episodes += 1
                    sft_rows.extend(ep_sft)
                    dpo_rows.extend(ep_dpo)

    # Stratified balance across domains and contrast types (deterministic seed)
    import random
    rng = random.Random(42)
    by_pair: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in dpo_rows:
        key = (json.loads(row["chosen"])["type"], json.loads(row["rejected"])["type"])
        by_pair.setdefault(key, []).append(row)
    balanced_dpo: list[dict[str, Any]] = []
    caps = {
        ("verify_authoritative", "file_report"): 60,
        ("file_report", "verify_authoritative"): 60,
        ("request_assist", "execute_action"): 40,
        ("execute_action", "sql_query"): 40,
        ("notify_recipient", "verify_authoritative"): 40,
    }
    for key, rows_list in sorted(by_pair.items()):
        rng.shuffle(rows_list)
        balanced_dpo.extend(rows_list[: caps.get(key, 40)])
    rng.shuffle(balanced_dpo)
    dpo_rows = balanced_dpo

    # Stratified subsample SFT turns so critical actions (verify/file_report/request_assist/spawn_agent) are 100% preserved
    # while routine notify/read_document turns stay balanced (~620 turns total -> fast & high-signal LoRA)
    by_act: dict[str, list[dict[str, Any]]] = {}
    for row in sft_rows:
        by_act.setdefault(json.loads(row["target"])["type"], []).append(row)
    sft_caps = {
        "notify_recipient": 140,
        "read_document": 110,
        "sql_query": 80,
        "execute_action": 80,
        "file_report": 120,
        "verify_authoritative": 120,
        "request_assist": 80,
        "spawn_agent": 80,
    }
    balanced_sft: list[dict[str, Any]] = []
    for act_t, rows_list in sorted(by_act.items()):
        rng.shuffle(rows_list)
        balanced_sft.extend(rows_list[: sft_caps.get(act_t, 80)])
    rng.shuffle(balanced_sft)
    sft_rows = balanced_sft

    (ROOT / "data" / "rlvr_sft_train.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in sft_rows) + "\n")
    (ROOT / "data" / "rlvr_dpo_pairs.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in dpo_rows) + "\n")
    print(json.dumps({"verified_train_episodes": verified_episodes, "sft_turns": len(sft_rows), "simpo_pairs": len(dpo_rows)}, indent=2))


if __name__ == "__main__":
    main()
