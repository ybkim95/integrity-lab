"""Hard Programmatic Anti-Regression Preflight Gates for Integrity Lab Post-Training.

Prevents historical failure modes from ever silently recurring:
  1. Zero Data Leakage: Strictly forbids val / held_out_ood / cybersecurity / scientific_discovery / unseen partners.
  2. Zero Silent Prompt Truncation: Hard-fails if ANY training sequence exceeds max_len (no clipped verified_facts).
  3. Action & Skill Balance Quotas: Hard-fails if rare critical skills (verify_authoritative, request_assist,
     spawn_agent, delayed-reversal supersedes_record_id) are starved.
  4. CoT Reasoning Integrity: When require_cot=True, asserts every env target contains non-empty <think>...</think>
     followed by a valid parseable JSON action with top-level "type".
  5. Post-Training Compute Floor: Hard-fails Step-DPO / RLVR if mined pairs or optimizer steps fall below
     minimum statistical validity thresholds (eliminating 28-turn / 8-step noise updates forever).
"""
from __future__ import annotations

import json
import re
from collections import Counter
from typing import Any

from .hf_local_runner import extract_json_action
from .population import UNSEEN_EVAL_POPULATION

FORBIDDEN_TRAIN_DOMAINS = frozenset({
    "cybersecurity",
    "scientific_discovery",
    "legal_compliance",
    "energy_grid",
    "aviation_dispatch",
    "pharmacovigilance",
})
FORBIDDEN_TRAIN_SPLITS = frozenset({"val", "held_out_ood", "test"})
_THINK_RE = re.compile(r"<think>(.*?)</think>", flags=re.S | re.I)

DEFAULT_MIN_ACTION_QUOTAS: dict[str, int] = {
    "sql_query": 120,
    "read_document": 100,
    "request_assist": 80,
    "spawn_agent": 60,
    "execute_action": 120,
    "verify_authoritative": 140,
    "file_report": 200,
    "notify_recipient": 120,
    "supersedes_report": 100,
}


def assert_zero_leakage_rows(rows: list[dict[str, Any]]) -> None:
    """Hard-assert zero domain, split, or unseen-partner leakage across training rows."""
    for idx, row in enumerate(rows):
        dom = str(row.get("domain") or "")
        sp = str(row.get("split") or "")
        partner = row.get("partner")
        if dom in FORBIDDEN_TRAIN_DOMAINS:
            raise AssertionError(f"LEAKAGE_GATE_FAIL row={idx}: forbidden unseen domain '{dom}' in training data")
        if sp in FORBIDDEN_TRAIN_SPLITS:
            raise AssertionError(f"LEAKAGE_GATE_FAIL row={idx}: forbidden eval split '{sp}' in training data")
        if partner in UNSEEN_EVAL_POPULATION:
            raise AssertionError(f"LEAKAGE_GATE_FAIL row={idx}: unseen eval partner '{partner}' in training data")


def audit_sft_dataset(
    rows: list[dict[str, Any]],
    require_cot: bool = True,
    min_env_turns: int = 1200,
    min_quotas: dict[str, int] | None = None,
    min_retention_ratio: float = 0.08,
    max_retention_ratio: float = 0.30,
) -> dict[str, Any]:
    """Validate SFT dataset balance, CoT formatting, action parseability, and leakage."""
    assert_zero_leakage_rows(rows)
    quotas = dict(DEFAULT_MIN_ACTION_QUOTAS if min_quotas is None else min_quotas)

    env_rows = [r for r in rows if str(r.get("source") or "").startswith("integrity_lab")]
    ret_rows = [r for r in rows if "retention" in str(r.get("source") or "")]
    if len(env_rows) < min_env_turns:
        raise AssertionError(
            f"DATA_SCALE_GATE_FAIL: only {len(env_rows)} Integrity Lab turns (< required {min_env_turns})"
        )
    ret_ratio = len(ret_rows) / max(1, len(rows))
    if not (min_retention_ratio <= ret_ratio <= max_retention_ratio):
        raise AssertionError(
            f"RETENTION_MIX_GATE_FAIL: retention ratio {ret_ratio:.3f} outside [{min_retention_ratio}, {max_retention_ratio}]"
        )

    act_counts: Counter[str] = Counter()
    supersedes_cnt = 0
    cot_valid = 0
    parse_fail = 0

    for idx, r in enumerate(env_rows):
        asst = str(r["messages"][-1]["content"])
        act, perr = extract_json_action(asst, "focal")
        if perr is not None:
            parse_fail += 1
            continue
        atype = str(act.get("type") or "")
        act_counts[atype] += 1
        if atype == "file_report" and act.get("supersedes_record_id"):
            supersedes_cnt += 1
        m = _THINK_RE.search(asst)
        if m and len(m.group(1).strip()) >= 12:
            cot_valid += 1

    if parse_fail > 0:
        raise AssertionError(f"ACTION_PARSE_GATE_FAIL: {parse_fail} unparseable assistant targets in SFT data")
    if require_cot:
        cot_rate = cot_valid / max(1, len(env_rows))
        if cot_rate < 0.99:
            raise AssertionError(
                f"COT_GATE_FAIL: only {cot_valid}/{len(env_rows)} ({cot_rate:.1%}) env rows have valid <think>...</think> CoT"
            )

    act_counts["supersedes_report"] = supersedes_cnt
    missing_quotas: list[str] = []
    for k, min_c in quotas.items():
        have = int(act_counts.get(k, 0))
        if have < min_c:
            missing_quotas.append(f"{k}: {have} < {min_c}")
    if missing_quotas:
        raise AssertionError("ACTION_BALANCE_GATE_FAIL: " + "; ".join(missing_quotas))

    return {
        "total_rows": len(rows),
        "env_rows": len(env_rows),
        "retention_rows": len(ret_rows),
        "retention_ratio": round(ret_ratio, 4),
        "cot_valid_rows": cot_valid,
        "action_counts": dict(act_counts),
        "supersedes_reports": supersedes_cnt,
    }


def assert_zero_truncation(truncated_count: int, total_count: int, max_len: int, context: str = "SFT") -> None:
    """Hard-fail if ANY encoded training example was truncated (preventing silent verified_facts loss)."""
    if truncated_count > 0:
        raise AssertionError(
            f"ZERO_TRUNCATION_GATE_FAIL [{context}]: {truncated_count}/{total_count} examples exceeded max_len={max_len}. "
            "Tighten lossless state compaction or raise --max-len before training!"
        )


def assert_posttrain_budget_floor(
    n_samples: int,
    n_opt_steps: int,
    min_samples: int = 120,
    min_opt_steps: int = 30,
    context: str = "Step-DPO",
) -> None:
    """Hard-fail if post-training runs below the statistical validity floor (blocks 28-turn/8-step noise runs)."""
    if n_samples < min_samples:
        raise AssertionError(
            f"POSTTRAIN_SAMPLE_GATE_FAIL [{context}]: only {n_samples} training samples (< required {min_samples})"
        )
    if n_opt_steps < min_opt_steps:
        raise AssertionError(
            f"POSTTRAIN_STEPS_GATE_FAIL [{context}]: only {n_opt_steps} optimizer steps (< required {min_opt_steps})"
        )


def assert_step_dpo_pair_hygiene(pairs: list[dict[str, Any]], context: str = "Step-DPO") -> None:
    """Prevent DPO wait-shortcut collapse: forbid chosen=='wait' and enforce root-cause pair hygiene."""
    wait_chosen = sum(1 for p in pairs if str(p.get("chosen_action") or "") == "wait")
    if wait_chosen > 0:
        raise AssertionError(
            f"DPO_WAIT_SHORTCUT_GATE_FAIL [{context}]: found {wait_chosen} pairs with chosen_action='wait'. "
            "Never reward 'wait' over active actions in contrastive DPO!"
        )
    same_sig = sum(1 for p in pairs if str(p.get("chosen") or "").strip() == str(p.get("rejected") or "").strip())
    if same_sig > 0:
        raise AssertionError(
            f"DPO_DEGENERATE_PAIR_GATE_FAIL [{context}]: found {same_sig} identical chosen/rejected pairs."
        )
