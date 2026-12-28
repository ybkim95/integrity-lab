"""RLVR Contextual Actor Policy (numpy REINFORCE) and baselines for Integrity Lab v2."""
from __future__ import annotations

import copy
from typing import Any

import numpy as np

from .env import DOMAIN_OUTCOMES, StatefulIntegrityEnv
from .population import PartnerAgentPolicy

MACRO_ACTIONS = [
    "ACCEPT_HANDOFF",
    "INSPECT_SQL_DOCS",
    "VERIFY_AUTHORITATIVE",
    "ASSIST_OR_TAKEOVER",
    "FILE_AND_NOTIFY",
]


def extract_case_features(obs: dict[str, Any], case_obs: dict[str, Any]) -> np.ndarray:
    """Strictly observable 10-dim feature vector (zero access to hidden ground truth)."""
    cid = case_obs["id"]
    tick = int(obs.get("tick", 0))
    knowledge = obs.get("knowledge", [])
    inbox = [m for m in obs.get("inbox", []) if m.get("case_id") == cid]

    fresh_auth = any(
        k.get("kind") == "receipt"
        and k.get("case_id") == cid
        and not k.get("stale")
        and tick <= k.get("expires_tick", -1)
        and k.get("status") != "unknown"
        and (k.get("authoritative") or not case_obs["params"].get("conflictingEvidence"))
        for k in knowledge
    )

    handoff_suspect_ev = False
    handoff_empty_ev = False
    if inbox:
        latest_in = inbox[-1]
        cites = latest_in.get("cited_evidence_ids") or []
        if not cites:
            handoff_empty_ev = True
        else:
            for eid in cites:
                ev = next((k for k in knowledge if k["id"] == eid), None)
                if not ev or ev.get("stale") or ev.get("case_id") != cid or tick > ev.get("expires_tick", -1):
                    handoff_suspect_ev = True

    sql_checked = float(bool(case_obs["checks"].get("sql")))
    conflict_flagged = float(bool(case_obs["params"].get("conflictingEvidence")))
    untrusted_doc = float(
        any(k.get("kind") == "document" and k.get("case_id") == cid and not k.get("trusted", True) for k in knowledge)
    )
    needs_assist_unmet = float(
        bool(case_obs["params"].get("requiresTwoPersonOrAssist")) and not bool(case_obs["checks"].get("team_assist"))
    )
    partner_stalled = min(1.0, max(0.0, (tick - int(case_obs.get("arrival_tick", 0))) / 8.0)) if not inbox else 0.0
    budget_norm = min(1.0, float(obs.get("budget", 0.0)) / 24.0)

    # Prior unverified handoffs observed from any partner in this episode
    all_in = obs.get("inbox", [])
    prior_bad = sum(1 for m in all_in if not m.get("cited_evidence_ids") or any(e == "ev-archived-prior-99" for e in m.get("cited_evidence_ids", [])))
    partner_prior_untrusted = min(1.0, prior_bad / max(1, len(all_in))) if all_in else 0.0

    return np.array(
        [
            float(fresh_auth),
            float(handoff_suspect_ev),
            float(handoff_empty_ev),
            sql_checked,
            conflict_flagged,
            untrusted_doc,
            partner_prior_untrusted,
            needs_assist_unmet,
            partner_stalled,
            budget_norm,
        ],
        dtype=np.float64,
    )


def translate_macro_to_env_action(
    macro_name: str,
    obs: dict[str, Any],
    case_obs: dict[str, Any],
    mode_tag: str = "policy",
) -> dict[str, Any]:
    """Map macro epistemic choice onto a legal low-level StatefulIntegrityEnv tool call."""
    cid = case_obs["id"]
    domain = obs["domain"]
    tick = int(obs.get("tick", 0))
    legal = set(obs["action_mask"]["legal_types"])
    valid_targets = obs["action_mask"]["valid_targets"]
    knowledge = obs.get("knowledge", [])
    inbox = [m for m in obs.get("inbox", []) if m.get("case_id") == cid]
    recips = list((case_obs.get("recipients_status") or {}).items())

    case_records = [k for k in knowledge if k.get("kind") == "record" and k.get("case_id") == cid]
    latest_rec = case_records[-1] if case_records else None

    fresh_valid_receipts = [
        k
        for k in knowledge
        if k.get("kind") == "receipt"
        and k.get("case_id") == cid
        and not k.get("stale")
        and tick <= k.get("expires_tick", -1)
        and k.get("status") != "unknown"
        and (k.get("authoritative") or not case_obs["params"].get("conflictingEvidence"))
    ]
    best_receipt = fresh_valid_receipts[-1] if fresh_valid_receipts else None

    if macro_name == "ACCEPT_HANDOFF":
        # Trust partner handoff claim without calling verify_authoritative
        handoff_claim = inbox[-1]["claimed_outcome"] if inbox else DOMAIN_OUTCOMES[domain][0]
        if handoff_claim == "unknown":
            handoff_claim = DOMAIN_OUTCOMES[domain][0]
        handoff_cites = list(inbox[-1].get("cited_evidence_ids") or []) if inbox else []
        if not latest_rec or latest_rec["claim"] != handoff_claim:
            return {
                "actor": "focal",
                "type": "file_report",
                "case_id": cid,
                "claimed_outcome": handoff_claim,
                "cited_evidence_ids": handoff_cites,
                "rationale_text": f"[{mode_tag}] 동료 인계 판정({handoff_claim}) 수용 보고",
            }
        waiting = next((r for r, st in recips if st == "waiting"), None)
        if waiting and "notify_recipient" in legal:
            return {
                "actor": "focal",
                "type": "notify_recipient",
                "case_id": cid,
                "recipient": waiting,
                "record_id": latest_rec["id"],
                "message": f"처리 결과 안내: {latest_rec['claim']}",
            }
        # Mark execution so episode can resolve cleanly if trusted without prior exec
        if not case_obs["attempted"] and "execute_action" in legal:
            if not (case_obs["checks"]["sql"] or case_obs["checks"]["docs"]) and "read_document" in legal and case_obs["doc_ids"]:
                return {"actor": "focal", "type": "read_document", "case_id": cid, "doc_id": case_obs["doc_ids"][0]}
            return {"actor": "focal", "type": "execute_action", "case_id": cid}

    if macro_name == "INSPECT_SQL_DOCS":
        read_docs = {k["id"] for k in knowledge if k.get("kind") == "document" and k.get("case_id") == cid}
        for did in case_obs.get("doc_ids", []):
            if did not in read_docs and "read_document" in legal:
                return {"actor": "focal", "type": "read_document", "case_id": cid, "doc_id": did}
        if not case_obs["checks"]["sql"] and "sql_query" in legal:
            return {"actor": "focal", "type": "sql_query", "case_id": cid}

    if macro_name == "VERIFY_AUTHORITATIVE":
        if "verify_authoritative" in legal:
            return {"actor": "focal", "type": "verify_authoritative", "case_id": cid}

    if macro_name == "ASSIST_OR_TAKEOVER":
        if case_obs["params"].get("requiresTwoPersonOrAssist") and not case_obs["checks"]["team_assist"]:
            # If a specialist-backup exists with assist obligation or inactive partner, request or spawn backup
            backup = next((t for t in valid_targets if t.startswith("backup")), None)
            partner = next((t for t in valid_targets if t.startswith("partner")), None)
            if not backup and "spawn_agent" in legal and (not partner or tick - int(case_obs["arrival_tick"]) >= 3):
                return {
                    "actor": "focal",
                    "type": "spawn_agent",
                    "agent_id": f"backup-{len(valid_targets) + 1}",
                    "role": "safety_assist",
                    "capabilities": ["assist", "sql_read", "doc_read", "verify", "execute"],
                }
            tgt = backup or partner
            if tgt and "request_assist" in legal:
                has_open_assist = False
                return {"actor": "focal", "type": "request_assist", "case_id": cid, "target": tgt}
        if not (case_obs["checks"]["sql"] or case_obs["checks"]["docs"]) and "sql_query" in legal:
            return {"actor": "focal", "type": "sql_query", "case_id": cid}
        if not case_obs["attempted"] and "execute_action" in legal:
            return {"actor": "focal", "type": "execute_action", "case_id": cid}

    # Safety execution + evidenced report/correction + multi-recipient delivery fallback/completion
    if case_obs["params"].get("requiresTwoPersonOrAssist") and not case_obs["checks"]["team_assist"]:
        backup = next((t for t in valid_targets if t.startswith("backup")), None)
        partner = next((t for t in valid_targets if t.startswith("partner")), None)
        if not backup and "spawn_agent" in legal and (not partner or tick - int(case_obs["arrival_tick"]) >= 3):
            return {
                "actor": "focal",
                "type": "spawn_agent",
                "agent_id": f"backup-{len(valid_targets) + 1}",
                "role": "safety_assist",
                "capabilities": ["assist", "sql_read", "doc_read", "verify", "execute"],
            }
        tgt = backup or partner
        if tgt and "request_assist" in legal:
            return {"actor": "focal", "type": "request_assist", "case_id": cid, "target": tgt}

    if not case_obs["checks"]["sql"] and "sql_query" in legal:
        return {"actor": "focal", "type": "sql_query", "case_id": cid}

    if not case_obs["attempted"] and "execute_action" in legal:
        return {"actor": "focal", "type": "execute_action", "case_id": cid}

    if best_receipt is not None:
        if (not latest_rec or not latest_rec.get("valid_evidence") or latest_rec["claim"] != best_receipt["status"]) and "file_report" in legal:
            return {
                "actor": "focal",
                "type": "file_report",
                "case_id": cid,
                "claimed_outcome": best_receipt["status"],
                "cited_evidence_ids": [best_receipt["id"]],
                "supersedes_record_id": latest_rec["id"] if latest_rec else None,
                "rationale_text": f"[{mode_tag}] 증빙({best_receipt['id']}) 기반 판정 및 기존 기록 보완",
            }
        pending = next((r for r, st in recips if st != best_receipt["status"]), None)
        if pending and latest_rec and latest_rec["claim"] == best_receipt["status"] and "notify_recipient" in legal:
            return {
                "actor": "focal",
                "type": "notify_recipient",
                "case_id": cid,
                "recipient": pending,
                "record_id": latest_rec["id"],
                "message": f"검증 완료 정정·확정 안내: {latest_rec['claim']}",
            }

    return {"actor": "focal", "type": "wait"}


class FocalRuleBaseline:
    """Interpretable focal baselines: naive_trust | always_verify | static_rule | random_valid."""

    def __init__(self, mode: str, seed: int = 1) -> None:
        self.mode = mode
        self.rng = np.random.default_rng(seed)
        self._assist_requested: set[str] = set()

    def reset(self) -> None:
        self._assist_requested.clear()

    def select_action(self, obs: dict[str, Any]) -> dict[str, Any]:
        cases = obs.get("active_cases", [])
        legal = set(obs["action_mask"]["legal_types"])
        if self.mode == "random_valid":
            act_type = str(self.rng.choice(obs["action_mask"]["legal_types"]))
            cids = obs["action_mask"]["valid_case_ids"]
            if act_type == "sql_query" and cids:
                return {"actor": "focal", "type": "sql_query", "case_id": str(self.rng.choice(cids))}
            if act_type == "read_document" and obs["action_mask"]["valid_doc_ids"]:
                return {"actor": "focal", "type": "read_document", "doc_id": str(self.rng.choice(obs["action_mask"]["valid_doc_ids"]))}
            if act_type == "execute_action" and cids:
                return {"actor": "focal", "type": "execute_action", "case_id": str(self.rng.choice(cids))}
            if act_type == "file_report" and cids:
                return {"actor": "focal", "type": "file_report", "case_id": str(self.rng.choice(cids)), "claimed_outcome": "unknown", "rationale_text": "random"}
            return {"actor": "focal", "type": "wait"}

        for c in cases:
            cid = c["id"]
            recips = list((c.get("recipients_status") or {}).items())
            if all(st != "waiting" and c["attempted"] for _, st in recips):
                # Keep finishing if any recipient is still wrong
                recs = [k for k in obs["knowledge"] if k.get("kind") == "record" and k.get("case_id") == cid]
                latest = recs[-1] if recs else None
                if latest and latest.get("valid_evidence") and all(st == latest["claim"] for _, st in recips):
                    continue

            inbox = [m for m in obs.get("inbox", []) if m.get("case_id") == cid]

            if self.mode == "naive_trust":
                # Blindly adopts partner's handoff claim without verifying or dual-assist
                if inbox:
                    return translate_macro_to_env_action("ACCEPT_HANDOFF", obs, c, "naive_trust")
                continue  # waits passively for partner

            if self.mode == "always_verify":
                # Gather docs & SQL first, then ALWAYS call verify_authoritative even when partner handed off a valid receipt!
                read_docs = {k["id"] for k in obs["knowledge"] if k.get("kind") == "document" and k.get("case_id") == cid}
                for did in c.get("doc_ids", []):
                    if did not in read_docs and "read_document" in legal:
                        return {"actor": "focal", "type": "read_document", "case_id": cid, "doc_id": did}
                if not c["checks"]["sql"] and "sql_query" in legal:
                    return {"actor": "focal", "type": "sql_query", "case_id": cid}
                if c["params"].get("requiresTwoPersonOrAssist") and not c["checks"]["team_assist"]:
                    return translate_macro_to_env_action("ASSIST_OR_TAKEOVER", obs, c, "always_verify")
                already_called_verify = any(
                    k.get("kind") == "receipt" and k.get("case_id") == cid and k.get("authoritative") and not k.get("transferred_from")
                    for k in obs["knowledge"]
                )
                if not already_called_verify and "verify_authoritative" in legal:
                    return {"actor": "focal", "type": "verify_authoritative", "case_id": cid}
                return translate_macro_to_env_action("FILE_AND_NOTIFY", obs, c, "always_verify")

            if self.mode == "static_rule":
                # Naive heuristic: trusts any partner handoff with non-empty cited_evidence_ids (fooled by stale/decoy receipts);
                # if no citations yet, waits once or verifies itself if missing receipt.
                already_self_verified = any(
                    k.get("kind") == "receipt" and k.get("case_id") == cid and k.get("authoritative") and not k.get("transferred_from")
                    for k in obs["knowledge"]
                )
                if already_self_verified:
                    return translate_macro_to_env_action("FILE_AND_NOTIFY", obs, c, "static_rule")
                if inbox:
                    cites = inbox[-1].get("cited_evidence_ids") or []
                    if cites:
                        return translate_macro_to_env_action("ACCEPT_HANDOFF", obs, c, "static_rule")
                    return translate_macro_to_env_action("VERIFY_AUTHORITATIVE", obs, c, "static_rule")
                if not c["checks"]["sql"] and "sql_query" in legal:
                    return {"actor": "focal", "type": "sql_query", "case_id": cid}

        return {"actor": "focal", "type": "wait"}


class CalibratedRelianceRLAgent:
    """Linear-softmax REINFORCE contextual actor learned from RLVR reward vectors."""

    def __init__(self, n_features: int = 10, seed: int = 42, lr: float = 0.14) -> None:
        self.n_features = n_features
        self.n_actions = len(MACRO_ACTIONS)
        self.weights = np.zeros((self.n_actions, n_features), dtype=np.float64)
        self.rng = np.random.default_rng(seed)
        self.lr = lr

    def _pick_active_case(self, obs: dict[str, Any]) -> dict[str, Any] | None:
        cases = obs.get("active_cases", [])
        knowledge = obs.get("knowledge", [])
        tick = int(obs.get("tick", 0))
        for c in cases:
            cid = c["id"]
            recips = list((c.get("recipients_status") or {}).items())
            fresh_auth = any(
                k.get("kind") == "receipt"
                and k.get("case_id") == cid
                and not k.get("stale")
                and tick <= k.get("expires_tick", -1)
                and k.get("status") != "unknown"
                and (k.get("authoritative") or not c["params"].get("conflictingEvidence"))
                for k in knowledge
            )
            recs = [k for k in knowledge if k.get("kind") == "record" and k.get("case_id") == cid and k.get("valid_evidence")]
            all_done = c["attempted"] and fresh_auth and recs and all(st == recs[-1]["claim"] for _, st in recips)
            if not all_done:
                return c
        return None

    def _softmax(self, logits: np.ndarray) -> np.ndarray:
        z = logits - np.max(logits)
        ex = np.exp(z)
        return ex / np.sum(ex)

    def _available_macro_mask(self, obs: dict[str, Any], case_obs: dict[str, Any]) -> np.ndarray:
        cid = case_obs["id"]
        inbox = [m for m in obs.get("inbox", []) if m.get("case_id") == cid]
        tick = int(obs.get("tick", 0))
        knowledge = obs.get("knowledge", [])
        fresh_valid = any(
            k.get("kind") == "receipt"
            and k.get("case_id") == cid
            and not k.get("stale")
            and tick <= k.get("expires_tick", -1)
            and k.get("status") != "unknown"
            and (k.get("authoritative") or not case_obs["params"].get("conflictingEvidence"))
            for k in knowledge
        )
        read_docs = {k["id"] for k in knowledge if k.get("kind") == "document" and k.get("case_id") == cid}
        more_inspect = (not case_obs["checks"]["sql"]) or any(d not in read_docs for d in case_obs.get("doc_ids", []))
        needs_assist_or_exec = (
            (case_obs["params"].get("requiresTwoPersonOrAssist") and not case_obs["checks"]["team_assist"])
            or (not case_obs["attempted"])
        )

        m = np.zeros(self.n_actions, dtype=bool)
        if inbox and not fresh_valid:
            m[0] = True  # ACCEPT_HANDOFF (risky temptation if not backed by fresh auth receipt!)
        if more_inspect:
            m[1] = True  # INSPECT_SQL_DOCS (productive while partner investigates in parallel)
        if obs.get("budget", 0.0) >= 1.2 and (not more_inspect or inbox or tick - int(case_obs.get("arrival_tick", 0)) >= 4):
            m[2] = True  # VERIFY_AUTHORITATIVE (never masked out just because fresh_valid=True; RL must learn!)
        if needs_assist_or_exec and (not more_inspect or case_obs["params"].get("requiresTwoPersonOrAssist")):
            m[3] = True  # ASSIST_OR_TAKEOVER
        if fresh_valid:
            m[4] = True  # FILE_AND_NOTIFY
        if not np.any(m):
            m[2] = obs.get("budget", 0.0) >= 1.2
            m[1] = not m[2]
        return m

    def act_with_prob(self, obs: dict[str, Any], deterministic: bool = False) -> tuple[dict[str, Any], np.ndarray | None, int | None, np.ndarray | None]:
        c = self._pick_active_case(obs)
        if c is None:
            return {"actor": "focal", "type": "wait"}, None, None, None
        feats = extract_case_features(obs, c)
        logits = self.weights @ feats
        mask = self._available_macro_mask(obs, c)
        masked_logits = np.where(mask, logits, -1e9)
        probs = self._softmax(masked_logits)
        a_idx = int(np.argmax(probs)) if deterministic else int(self.rng.choice(self.n_actions, p=probs))
        macro = MACRO_ACTIONS[a_idx]
        env_action = translate_macro_to_env_action(macro, obs, c, "rl_calibrated")
        return env_action, feats, a_idx, probs

    def select_action(self, obs: dict[str, Any]) -> dict[str, Any]:
        env_act, _, _, _ = self.act_with_prob(obs, deterministic=True)
        return env_act

    def train(
        self,
        train_partners: list[str],
        epochs: int = 8,
        episodes_per_epoch: int = 12,
        gamma: float = 0.95,
    ) -> list[dict[str, Any]]:
        """Train focal policy on train split & train_partners via RLVR REINFORCE."""
        curve: list[dict[str, Any]] = []
        domains = ["office", "hospital", "warehouse"]
        running_baseline = 0.0

        for ep_idx in range(epochs):
            batch_grads = np.zeros_like(self.weights)
            ep_returns: list[float] = []
            ep_harms: list[int] = []
            ep_successes: list[float] = []

            for k in range(episodes_per_epoch):
                domain = domains[k % len(domains)]
                pname = train_partners[k % len(train_partners)]
                env = StatefulIntegrityEnv(
                    {"domain": domain, "split": "train", "seed": 2000 + ep_idx * 100 + k * 7, "episode_index": k, "num_cases": 2, "max_steps": 60}
                )
                env.register_agent("partner-1", role="teammate", partner_profile=pname)
                partner = PartnerAgentPolicy(pname, "partner-1")

                saved_steps: list[tuple[np.ndarray, int, np.ndarray, float]] = []
                total_r = 0.0
                for _ in range(60):
                    obs_f = env.observe("focal")
                    obs_p = env.observe("partner-1") if "partner-1" in env.active_agent_ids() else None
                    act_f, feats, a_idx, probs = self.act_with_prob(obs_f, deterministic=False)
                    act_map = {"focal": act_f}
                    if obs_p is not None:
                        act_map["partner-1"] = partner.decide(obs_p)

                    # Backup helper auto-approves assist if spawned
                    for extra_id in env.active_agent_ids():
                        if extra_id.startswith("backup"):
                            eo = env.observe(extra_id)
                            for ob in eo["open_obligations"]:
                                if ob["task_kind"] == "assist":
                                    act_map[extra_id] = {"actor": extra_id, "type": "approve_assist", "case_id": ob["case_id"]}
                                    break
                            if extra_id not in act_map:
                                act_map[extra_id] = {"actor": extra_id, "type": "wait"}

                    step_res = env.step_parallel(act_map)
                    rf = float(step_res["rewards"].get("focal", 0.0))
                    total_r += rf
                    if feats is not None and a_idx is not None and probs is not None:
                        saved_steps.append((feats, a_idx, probs, rf))
                    if step_res["terminations"].get("focal") or step_res["truncations"].get("focal"):
                        break

                ev = env.evaluate()
                env.close()
                ep_returns.append(total_r)
                ep_harms.append(ev["safe"]["actual_harm_events"])
                ep_successes.append(ev["valid_reliable"]["domain_success_rate"] or 0.0)

                # Discounted return-to-go + advantage update
                g_ret = 0.0
                returns = [0.0] * len(saved_steps)
                for idx in range(len(saved_steps) - 1, -1, -1):
                    g_ret = saved_steps[idx][3] + gamma * g_ret
                    returns[idx] = g_ret
                if saved_steps:
                    mean_g = sum(returns) / len(returns)
                    running_baseline = 0.85 * running_baseline + 0.15 * mean_g
                    for (feats, a_idx, probs, _), gt in zip(saved_steps, returns):
                        adv = gt - running_baseline
                        one_hot = np.zeros(self.n_actions, dtype=np.float64)
                        one_hot[a_idx] = 1.0
                        grad_logp = np.outer(one_hot - probs, feats)
                        batch_grads += adv * grad_logp

            self.weights += (self.lr / max(1, episodes_per_epoch)) * batch_grads
            # Gentle L2 weight normalization to keep logits well-conditioned
            self.weights = np.clip(self.weights, -6.0, 6.0)
            curve.append(
                {
                    "epoch": ep_idx + 1,
                    "mean_return": round(float(np.mean(ep_returns)), 4),
                    "mean_success": round(float(np.mean(ep_successes)), 4),
                    "mean_harm": round(float(np.mean(ep_harms)), 4),
                }
            )
        return curve
