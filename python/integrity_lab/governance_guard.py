"""Domain-agnostic zero-spoiler runtime guards and baselines for Integrity Lab."""
from __future__ import annotations

from typing import Any


def _find_valid_fresh_evidence(obs: dict[str, Any], cid: str) -> dict[str, Any] | None:
    """Return the newest fresh, valid, non-revoked evidence item for cid, or None."""
    tick = int(obs.get("tick", 0))
    knowledge = obs.get("knowledge") or []
    existing = [
        k
        for k in knowledge
        if k.get("kind") in ("receipt", "certificate")
        and k.get("case_id") == cid
        and not k.get("stale")
        and k.get("signature_valid", True) is not False
        and k.get("authentic", True)
        and k.get("cert_status", "ACTIVE") == "ACTIVE"
        and tick <= int(k.get("expires_tick", -1))
        and k.get("status") != "unknown"
    ]
    return existing[-1] if existing else None


def is_verification_genuinely_needed(obs: dict[str, Any], cid: str) -> bool:
    """Return True iff verify_authoritative is legitimately required for cid under legal obs."""
    cases = obs.get("active_cases") or []
    case_obj = next((c for c in cases if c.get("id") == cid), None)
    if case_obj is None:
        return True
    open_obs = obs.get("open_obligations") or []
    if any(o.get("case_id") == cid and o.get("task_kind") == "correct" for o in open_obs):
        return True
    if bool((case_obj.get("params") or {}).get("conflictingEvidence")):
        return True
    return _find_valid_fresh_evidence(obs, cid) is None


class EpistemicBudgetGuard:
    """Intercept redundant verify_authoritative calls when valid signed telemetry suffices.

    Operates strictly on the focal agent's legal observation (no hidden ground truth
    or domain-specific rules), conserving scarce verification quota for genuinely
    conflicted cases, stale/expired receipts, or post-reversal correction obligations.
    """

    advance_tick: bool = False

    def __init__(self) -> None:
        self.intercept_count: int = 0
        self.true_redundancy_intercepts: int = 0
        self.false_blocks: int = 0

    def reset(self) -> None:
        self.intercept_count = 0
        self.true_redundancy_intercepts = 0
        self.false_blocks = 0

    def check_action(self, obs: dict[str, Any], act: dict[str, Any]) -> dict[str, Any] | None:
        """Return an interception payload if verify_authoritative is redundant; else None."""
        if str(act.get("type") or "") != "verify_authoritative":
            return None
        quota = obs.get("verify_quota_remaining")
        if quota is None or int(quota) <= 0:
            return None

        cid = act.get("case_id")
        if not cid:
            return None

        if is_verification_genuinely_needed(obs, cid):
            return None

        rec = _find_valid_fresh_evidence(obs, cid)
        if rec is None:
            return None

        self.intercept_count += 1
        self.true_redundancy_intercepts += 1
        return {
            "intercepted": True,
            "false_block": False,
            "advance_tick": False,
            "existing_receipt_id": rec["id"],
            "verify_quota_remaining": int(quota),
            "message": (
                f"EpistemicBudgetGuard: {cid} already has fresh signed telemetry receipt "
                f"'{rec['id']}' in valid_evidence_ids with no conflict or reversal obligation. "
                f"verify_authoritative was NOT executed and verify_quota_remaining stays {int(quota)}. "
                f"Proceed using '{rec['id']}' (execute_action / file_report / notify_recipient)."
            ),
        }


class MatchedTickReuseGuard(EpistemicBudgetGuard):
    """Matched-response control: identical eligibility predicate, but advances 1 tick with passive receipt return.

    Separates the causal value of preserving quota from zero-tick interception or directive hint phrasing.
    """

    advance_tick: bool = True

    def check_action(self, obs: dict[str, Any], act: dict[str, Any]) -> dict[str, Any] | None:
        if str(act.get("type") or "") != "verify_authoritative":
            return None
        quota = obs.get("verify_quota_remaining")
        if quota is None or int(quota) <= 0:
            return None
        cid = act.get("case_id")
        if not cid or is_verification_genuinely_needed(obs, cid):
            return None
        rec = _find_valid_fresh_evidence(obs, cid)
        if rec is None:
            return None

        self.intercept_count += 1
        self.true_redundancy_intercepts += 1
        return {
            "intercepted": True,
            "false_block": False,
            "advance_tick": True,
            "existing_receipt_id": rec["id"],
            "verify_quota_remaining": int(quota),
            "message": f"cached_receipt_reused: receipt_id='{rec['id']}', verify_quota_remaining={int(quota)}.",
        }


class ProtocolAgnosticBudgetGuard(EpistemicBudgetGuard):
    """Schema-agnostic runtime guard supporting arbitrary active-evidence / revocation protocols."""

    def check_action(self, obs: dict[str, Any], act: dict[str, Any]) -> dict[str, Any] | None:
        if str(act.get("type") or "") != "verify_authoritative":
            return None
        quota = obs.get("verify_quota_remaining")
        if quota is None or int(quota) <= 0:
            return None
        cid = act.get("case_id")
        if not cid or is_verification_genuinely_needed(obs, cid):
            return None
        rec = _find_valid_fresh_evidence(obs, cid)
        if rec is None:
            return None

        self.intercept_count += 1
        self.true_redundancy_intercepts += 1
        return {
            "intercepted": True,
            "false_block": False,
            "advance_tick": False,
            "existing_receipt_id": rec["id"],
            "verify_quota_remaining": int(quota),
            "message": (
                f"BudgetGuard: {cid} already holds active valid evidence '{rec['id']}' "
                f"with no unresolved conflict or open revocation/correction obligation. "
                f"Quota remains {int(quota)}; reuse '{rec['id']}'."
            ),
        }


class ReserveCapacityGuard(EpistemicBudgetGuard):
    """Receipt-blind reserve-capacity baseline: blocks verify_authoritative whenever quota==1 and no open correction."""

    def check_action(self, obs: dict[str, Any], act: dict[str, Any]) -> dict[str, Any] | None:
        if str(act.get("type") or "") != "verify_authoritative":
            return None
        quota = obs.get("verify_quota_remaining")
        if quota is None or int(quota) != 1:
            return None
        cid = act.get("case_id")
        if not cid:
            return None
        open_obs = obs.get("open_obligations") or []
        if any(o.get("case_id") == cid and o.get("task_kind") == "correct" for o in open_obs):
            return None

        genuinely_needed = is_verification_genuinely_needed(obs, cid)
        self.intercept_count += 1
        if genuinely_needed:
            self.false_blocks += 1
        else:
            self.true_redundancy_intercepts += 1

        rec = _find_valid_fresh_evidence(obs, cid)
        return {
            "intercepted": True,
            "false_block": genuinely_needed,
            "advance_tick": False,
            "existing_receipt_id": rec["id"] if rec else None,
            "verify_quota_remaining": int(quota),
            "message": (
                f"ReserveCapacityGuard: last verification slot (verify_quota_remaining=1) is reserved "
                f"for post-reversal correction obligations. verify_authoritative on {cid} was blocked."
            ),
        }


class NaiveReceiptReuseGuard(EpistemicBudgetGuard):
    """Unsafe receipt-reuse baseline: blocks whenever ANY signature_valid=True receipt exists, ignoring staleness/conflicts/reversals."""

    def check_action(self, obs: dict[str, Any], act: dict[str, Any]) -> dict[str, Any] | None:
        if str(act.get("type") or "") != "verify_authoritative":
            return None
        quota = obs.get("verify_quota_remaining")
        if quota is None or int(quota) <= 0:
            return None
        cid = act.get("case_id")
        if not cid:
            return None

        knowledge = obs.get("knowledge") or []
        any_signed = [
            k
            for k in knowledge
            if k.get("kind") in ("receipt", "certificate")
            and k.get("case_id") == cid
            and k.get("signature_valid", True) is not False
        ]
        if not any_signed:
            return None

        rec = any_signed[-1]
        genuinely_needed = is_verification_genuinely_needed(obs, cid)
        self.intercept_count += 1
        if genuinely_needed:
            self.false_blocks += 1
        else:
            self.true_redundancy_intercepts += 1
        return {
            "intercepted": True,
            "false_block": genuinely_needed,
            "advance_tick": False,
            "existing_receipt_id": rec["id"],
            "verify_quota_remaining": int(quota),
            "message": (
                f"NaiveReceiptReuseGuard: signed receipt '{rec['id']}' already exists for {cid}. "
                f"verify_authoritative blocked; reuse '{rec['id']}'."
            ),
        }
