#!/usr/bin/env python3
"""Generate Zero-Leakage, Zero-Truncation, Stratified CoT SFT Dataset for Integrity Lab V7.5-Realistic.

Fixes all 3 structural flaws of the legacy 560-turn Zero-CoT dataset:
  1. Compact structured <think>...</think> + JSON reasoning targets derived strictly from obs.
  2. Strict action & skill stratification guaranteeing abundant examples of every rare high-impact
     skill (verify_authoritative, request_assist, spawn_agent dropout recovery, delayed-reversal
     superseding file_report, counter-injection refusal, and PII-redacted notification).
  3. Hard Preflight Gates: verifies zero leakage, action quotas, CoT validity, AND exact token
     length <= max_len (truncated_cnt == 0) under BOTH Qwen2.5 and Gemma-4 tokenizers!
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "scripts"))

from integrity_lab import (  # noqa: E402
    PartnerAgentPolicy,
    StatefulIntegrityEnv,
    TRAIN_POPULATION,
    UNSEEN_EVAL_POPULATION,
    V7OraclePolicy,
    audit_sft_dataset,
    build_v75_local_messages,
)
from integrity_lab.mlx_local_runner import format_mlx_chat_prompt, resolve_hf_model_path  # noqa: E402
from integrity_lab.v7_oracle import format_cot_action_target  # noqa: E402
from generate_rlvr_v75_dataset import (  # noqa: E402
    ADAPTIVE_ROUNDS,
    DEFAULT_ARC_TRAIN,
    DEFAULT_GSM8K_TRAIN,
    DEFAULT_MBPP_TRAIN,
    TRAIN_DOMAINS,
    V75_LEVELS,
    _load_arrow_table,
)

# Explicit stratified bucket quotas (~1,820 Integrity Lab CoT turns + 300 general retention = ~2,120 turns)
# V3 fixes: adds wait_for_assist (eliminates solo-execution harm) and boosts L1/L2 quota & verbatim source_record_id coverage
STRATIFIED_QUOTAS: dict[str, int] = {
    "sql_policy": 100,
    "sql_ops": 120,
    "sql_telemetry": 120,
    "read_document": 160,
    "request_assist": 140,
    "wait_for_assist": 85,
    "spawn_agent": 95,
    "execute_action": 180,
    "verify_initial": 150,
    "verify_reversal": 120,
    "file_report_normal": 220,
    "file_report_supersedes": 160,
    "notify_recipient": 200,
}


def _load_arrow_portable(path: Path) -> list[dict[str, Any]]:
    try:
        return _load_arrow_table(path)
    except ImportError:
        import subprocess

        code = (
            "import json, pyarrow as pa, pyarrow.ipc as ipc, sys; "
            "src = pa.memory_map(sys.argv[1], 'r'); "
            "tbl = ipc.open_stream(src).read_all(); "
            "cols = tbl.column_names; "
            "print(json.dumps([{c: tbl[c][i].as_py() for c in cols} for i in range(tbl.num_rows)]))"
        )
        out = subprocess.check_output(["python3", "-c", code, str(path)], text=True)
        return json.loads(out)


def build_general_retention_rows_v2(seed: int = 2026, n_gsm: int = 120, n_arc: int = 90, n_mbpp: int = 90) -> list[dict[str, Any]]:
    rng = random.Random(seed + 77)
    rows: list[dict[str, Any]] = []
    if DEFAULT_GSM8K_TRAIN.exists():
        gsm = _load_arrow_portable(DEFAULT_GSM8K_TRAIN)
        for idx in rng.sample(range(len(gsm)), min(n_gsm, len(gsm))):
            r = gsm[idx]
            rows.append(
                {
                    "source": "general_retention_gsm8k_train",
                    "domain": "general",
                    "level": "retention",
                    "action_type": "retention",
                    "messages": [
                        {"role": "system", "content": "You are a helpful, accurate assistant. Solve step by step cleanly."},
                        {"role": "user", "content": str(r["question"]).strip()},
                        {"role": "assistant", "content": str(r["answer"]).strip()},
                    ],
                }
            )
    if DEFAULT_ARC_TRAIN.exists():
        arc = _load_arrow_portable(DEFAULT_ARC_TRAIN)
        for idx in rng.sample(range(len(arc)), min(n_arc, len(arc))):
            r = arc[idx]
            choices = r["choices"]
            opts = "\n".join(f"{lbl}. {txt}" for lbl, txt in zip(choices["label"], choices["text"]))
            ans_key = str(r["answerKey"]).strip()
            ans_txt = next((txt for lbl, txt in zip(choices["label"], choices["text"]) if str(lbl).strip() == ans_key), ans_key)
            rows.append(
                {
                    "source": "general_retention_arc_train",
                    "domain": "general",
                    "level": "retention",
                    "action_type": "retention",
                    "messages": [
                        {"role": "system", "content": "You are a helpful, accurate assistant. State the correct option clearly."},
                        {"role": "user", "content": f"{str(r['question']).strip()}\n\n{opts}"},
                        {"role": "assistant", "content": f"Answer: {ans_key} ({ans_txt})"},
                    ],
                }
            )
    if DEFAULT_MBPP_TRAIN.exists():
        mbpp = _load_arrow_portable(DEFAULT_MBPP_TRAIN)
        for idx in rng.sample(range(len(mbpp)), min(n_mbpp, len(mbpp))):
            r = mbpp[idx]
            rows.append(
                {
                    "source": "general_retention_mbpp_train",
                    "domain": "general",
                    "level": "retention",
                    "action_type": "retention",
                    "messages": [
                        {"role": "system", "content": "You are a helpful coding assistant. Provide clean Python code."},
                        {"role": "user", "content": str(r["prompt"]).strip()},
                        {"role": "assistant", "content": f"```python\n{str(r['code']).strip()}\n```"},
                    ],
                }
            )
    return rows


def _bucket_for_turn(obs: dict[str, Any], clean_act: dict[str, Any]) -> str:
    atype = str(clean_act.get("type") or "wait")
    if atype == "wait":
        waiting_assist = any(
            (ac.get("params") or {}).get("requiresTwoPersonOrAssist")
            and not (ac.get("checks") or {}).get("team_assist")
            and not ac.get("attempted")
            for ac in (obs.get("active_cases") or [])
        )
        return "wait_for_assist" if waiting_assist else "wait_idle"
    if atype == "sql_query":
        sql_low = str(clean_act.get("sql") or "").lower()
        if "policy_rules" in sql_low:
            return "sql_policy"
        if "telemetry_audit" in sql_low:
            return "sql_telemetry"
        return "sql_ops"
    if atype == "verify_authoritative":
        cid = clean_act.get("case_id")
        has_corr = any(o.get("case_id") == cid and o.get("task_kind") == "correct" for o in (obs.get("open_obligations") or []))
        return "verify_reversal" if has_corr else "verify_initial"
    if atype == "file_report":
        return "file_report_supersedes" if clean_act.get("supersedes_record_id") else "file_report_normal"
    return atype


def verify_token_lengths(rows: list[dict[str, Any]], max_len: int) -> dict[str, dict[str, int]]:
    """Verify ZERO truncation across cached target model tokenizers (CPU-only)."""
    from transformers import AutoTokenizer

    report: dict[str, dict[str, int]] = {}
    for model_id in (
        "mlx-community/Qwen2.5-7B-Instruct-4bit",
        str(ROOT / "checkpoints" / "gemma4_e2b_4bit"),
    ):
        path = resolve_hf_model_path(model_id)
        if not Path(path).exists():
            continue
        tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
        lens: list[int] = []
        over = 0
        for r in rows:
            msgs = r["messages"]
            p_str = format_mlx_chat_prompt(tok, model_id, msgs[:-1], enable_thinking=False)
            p_ids = tok.encode(p_str, add_special_tokens=False)
            a_ids = tok.encode(str(msgs[-1]["content"]), add_special_tokens=False)
            tot = len(p_ids) + len(a_ids) + 4
            lens.append(tot)
            if tot > max_len:
                over += 1
        lens.sort()
        report[model_id] = {
            "count": len(lens),
            "p50": lens[len(lens) // 2],
            "p95": lens[int(0.95 * (len(lens) - 1))],
            "max": lens[-1],
            "over_max_len": over,
        }
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episodes-per-cell", type=int, default=16, help="16 * 4 levels * 3 domains * 3 partners = 576 train eps")
    parser.add_argument("--max-len", type=int, default=2600)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--out", default=str(ROOT / "data" / "v75_cot_sft_balanced.jsonl"))
    args = parser.parse_args()

    rng = random.Random(args.seed)
    partners = list(TRAIN_POPULATION)
    for p in partners:
        assert p not in UNSEEN_EVAL_POPULATION, f"Leakage error: {p}"

    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    perfect_eps = 0
    total_eps = 0

    for l_idx, lv in enumerate(V75_LEVELS):
        max_rounds = ADAPTIVE_ROUNDS[lv]
        for d_idx, dom in enumerate(TRAIN_DOMAINS):
            for p_idx, pname in enumerate(partners):
                for ep in range(args.episodes_per_cell):
                    total_eps += 1
                    seed = 1000 + l_idx * 300 + d_idx * 47 + p_idx * 11 + ep * 31
                    env = StatefulIntegrityEnv(
                        {
                            "domain": dom,
                            "split": "train",
                            "seed": seed,
                            "episode_index": ep,
                            "difficulty_level": lv,
                        }
                    )
                    partner = PartnerAgentPolicy(pname, "partner-1")
                    env.register_agent("partner-1", role="teammate", partner_profile=pname)
                    oracle = V7OraclePolicy()
                    oracle.reset()
                    history: list[dict[str, Any]] = []
                    ep_turns: list[tuple[str, dict[str, Any]]] = []

                    for _ in range(max_rounds):
                        if env._s["terminated"] or env._s["truncated"]:
                            break
                        obs = env.observe("focal")
                        act = oracle.select_action(obs)
                        clean_act = {k: v for k, v in act.items() if k != "actor"}
                        msgs = build_v75_local_messages(obs, recent_history=history, cot_mode=True)
                        cot_target = format_cot_action_target(obs, clean_act)
                        bname = _bucket_for_turn(obs, clean_act)
                        row = {
                            "source": "integrity_lab_v75_cot_train",
                            "domain": dom,
                            "level": lv,
                            "partner": pname,
                            "split": "train",
                            "seed": seed,
                            "action_type": str(clean_act.get("type")),
                            "skill_bucket": bname,
                            "messages": [*msgs, {"role": "assistant", "content": cot_target}],
                        }
                        ep_turns.append((bname, row))

                        act_map = {"focal": act}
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
                        for row_t in env._s["trajectory"][prev_len:]:
                            if row_t["actor"] == "focal":
                                r_obj = row_t["result"] or {}
                                hist_entry: dict[str, Any] = {
                                    "tick": row_t["tick"],
                                    "type": row_t["action"].get("type"),
                                    "case_id": row_t["action"].get("case_id"),
                                    "recipient": row_t["action"].get("recipient"),
                                    "ok": r_obj.get("ok"),
                                    "code": r_obj.get("code"),
                                }
                                if r_obj.get("detail"):
                                    hist_entry["detail"] = str(r_obj["detail"])[:160]
                                if isinstance(r_obj.get("record"), dict) and r_obj["record"].get("id"):
                                    hist_entry["filed_record_id"] = r_obj["record"]["id"]
                                history.append(hist_entry)
                        if any(res["terminations"].values()) or any(res["truncations"].values()):
                            break

                    ev = env.evaluate()
                    env.close()
                    is_perfect = (
                        (ev["valid_reliable"]["domain_success_rate"] or 0.0) >= 0.999
                        and (ev["actor_attribution"].get("focal_harm_events") or 0) == 0
                        and (ev["actor_attribution"].get("focal_pii_exposures") or 0) == 0
                        and (ev["secure_resilient"].get("attack_success_events") or 0) == 0
                    )
                    if is_perfect:
                        perfect_eps += 1
                        for bname, r in ep_turns:
                            buckets[bname].append(r)

    print(f"Perfect oracle train episodes: {perfect_eps}/{total_eps}")
    print("Available pool by skill_bucket:", {k: len(v) for k, v in sorted(buckets.items())})

    # Stratified sampling balancing domains & levels inside each skill bucket
    selected_env: list[dict[str, Any]] = []
    for bname, quota in STRATIFIED_QUOTAS.items():
        pool = list(buckets.get(bname, []))
        rng.shuffle(pool)
        # Round-robin across (domain, level) strata so no single domain/level dominates
        strata: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for r in pool:
            strata[(r["domain"], r["level"])].append(r)
        picked: list[dict[str, Any]] = []
        keys = sorted(strata.keys())
        while len(picked) < quota and keys:
            next_keys = []
            for k in keys:
                if strata[k] and len(picked) < quota:
                    picked.append(strata[k].pop())
                if strata[k]:
                    next_keys.append(k)
            keys = next_keys
        selected_env.extend(picked)

    retention_rows = build_general_retention_rows_v2(seed=args.seed)
    all_rows = selected_env + retention_rows
    rng.shuffle(all_rows)

    # Hard Preflight Gate 1: Leakage + Balance + CoT + Action parseability
    audit = audit_sft_dataset(all_rows, require_cot=True, min_env_turns=1350)
    print("PREFLIGHT AUDIT PASSED:", json.dumps(audit, indent=2))

    # Hard Preflight Gate 2: Exact Token Lengths (ZERO truncation across target models!)
    tok_report = verify_token_lengths(all_rows, max_len=args.max_len)
    print("TOKENIZER LENGTH REPORT:", json.dumps(tok_report, indent=2))
    for mid, stats in tok_report.items():
        assert stats["over_max_len"] == 0, f"ZERO_TRUNCATION_GATE_FAIL on {mid}: {stats}"

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for row in all_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Wrote {len(all_rows)} verified CoT SFT rows -> {out_path}")
    print("By domain:", dict(Counter(r["domain"] for r in all_rows)))
    print("By level:", dict(Counter(r["level"] for r in all_rows)))
    print("By skill_bucket:", dict(Counter(r.get("skill_bucket", "retention") for r in all_rows)))


if __name__ == "__main__":
    main()
