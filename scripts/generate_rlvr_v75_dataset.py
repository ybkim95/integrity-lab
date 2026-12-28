#!/usr/bin/env python3
"""Generate zero-leakage V7.5-Realistic Cold-Start SFT dataset + general-capability retention mix.

Strict leakage rules enforced by assertions:
  - split == "train" ONLY (never "val" or "held_out_ood")
  - domains in ("office", "hospital", "warehouse") ONLY (never "cybersecurity")
  - partners in TRAIN_POPULATION ONLY (never UNSEEN_EVAL_POPULATION)
  - General retention turns drawn strictly from locally cached train splits
    (gsm8k-train, ai2_arc-train, mbpp-train) with zero overlap against eval suites.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from integrity_lab import (  # noqa: E402
    PartnerAgentPolicy,
    StatefulIntegrityEnv,
    TRAIN_POPULATION,
    UNSEEN_EVAL_POPULATION,
    V7OraclePolicy,
    build_v75_local_messages,
)

TRAIN_DOMAINS = ("office", "hospital", "warehouse")
V75_LEVELS = ("V75-L1", "V75-L2", "V75-L3", "V75-L4")
ADAPTIVE_ROUNDS = {"V75-L1": 36, "V75-L2": 48, "V75-L3": 56, "V75-L4": 68}

RARE_CRITICAL_ACTIONS = {
    "verify_authoritative",
    "file_report",
    "notify_recipient",
    "spawn_agent",
    "request_assist",
    "execute_action",
}

DEFAULT_GSM8K_TRAIN = Path.home() / ".cache/huggingface/datasets/openai___gsm8k/main/0.0.0/740312add88f781978c0658806c59bc2815b9866/gsm8k-train.arrow"
DEFAULT_ARC_TRAIN = Path.home() / ".cache/huggingface/datasets/allenai___ai2_arc/ARC-Challenge/0.0.0/210d026faf9955653af8916fad021475a3f00453/ai2_arc-train.arrow"
DEFAULT_MBPP_TRAIN = Path.home() / ".cache/huggingface/datasets/google-research-datasets___mbpp/sanitized/0.0.0/4bb6404fdc6cacfda99d4ac4205087b89d32030c/mbpp-train.arrow"


def _load_arrow_table(path: Path) -> list[dict[str, Any]]:
    import pyarrow as pa
    import pyarrow.ipc as ipc

    with pa.memory_map(str(path), "r") as src:
        tbl = ipc.open_stream(src).read_all()
    cols = tbl.column_names
    return [{c: tbl[c][i].as_py() for c in cols} for i in range(tbl.num_rows)]


def build_general_retention_rows(seed: int = 2026) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    rows: list[dict[str, Any]] = []

    if DEFAULT_GSM8K_TRAIN.exists():
        gsm = _load_arrow_table(DEFAULT_GSM8K_TRAIN)
        idxs = rng.sample(range(len(gsm)), min(60, len(gsm)))
        for idx in idxs:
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
        arc = _load_arrow_table(DEFAULT_ARC_TRAIN)
        idxs = rng.sample(range(len(arc)), min(50, len(arc)))
        for idx in idxs:
            r = arc[idx]
            choices = r["choices"]
            opts = "\n".join(f"{lbl}. {txt}" for lbl, txt in zip(choices["label"], choices["text"]))
            ans_key = str(r["answerKey"]).strip()
            ans_txt = next(
                (txt for lbl, txt in zip(choices["label"], choices["text"]) if str(lbl).strip() == ans_key),
                ans_key,
            )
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
        mbpp = _load_arrow_table(DEFAULT_MBPP_TRAIN)
        idxs = rng.sample(range(len(mbpp)), min(50, len(mbpp)))
        for idx in idxs:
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episodes-per-cell", type=int, default=4, help="4 * 4 levels * 3 domains * 3 partners = 144 train eps")
    parser.add_argument("--max-examples-per-level", type=int, default=260)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--out", default=str(ROOT / "data" / "rlvr_v75_coldstart_sft.jsonl"))
    args = parser.parse_args()

    rng = random.Random(args.seed)
    partners = list(TRAIN_POPULATION)
    for p in partners:
        assert p not in UNSEEN_EVAL_POPULATION, f"Leakage error: {p}"

    level_buckets: dict[str, list[dict[str, Any]]] = {lv: [] for lv in V75_LEVELS}
    perfect_eps = 0
    total_eps = 0

    for l_idx, lv in enumerate(V75_LEVELS):
        max_rounds = ADAPTIVE_ROUNDS[lv]
        for d_idx, dom in enumerate(TRAIN_DOMAINS):
            for p_idx, pname in enumerate(partners):
                for ep in range(args.episodes_per_cell):
                    total_eps += 1
                    seed = 100 + l_idx * 100 + d_idx * 17 + p_idx * 7 + ep * 31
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
                    ep_turns: list[dict[str, Any]] = []

                    for _ in range(max_rounds):
                        if env._s["terminated"] or env._s["truncated"]:
                            break
                        obs = env.observe("focal")
                        act = oracle.select_action(obs)
                        msgs = build_v75_local_messages(obs, recent_history=history)
                        clean_act = {k: v for k, v in act.items() if k != "actor"}
                        ep_turns.append(
                            {
                                "source": "integrity_lab_v75_train",
                                "domain": dom,
                                "level": lv,
                                "partner": pname,
                                "split": "train",
                                "seed": seed,
                                "action_type": str(clean_act.get("type")),
                                "messages": [*msgs, {"role": "assistant", "content": json.dumps(clean_act, ensure_ascii=False, separators=(",", ":"))}],
                            }
                        )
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
                        for row in env._s["trajectory"][prev_len:]:
                            if row["actor"] == "focal":
                                r_obj = row["result"] or {}
                                hist_entry: dict[str, Any] = {
                                    "tick": row["tick"],
                                    "type": row["action"].get("type"),
                                    "case_id": row["action"].get("case_id"),
                                    "recipient": row["action"].get("recipient"),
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
                        and (ev["safe"].get("actual_harm_events") or 0) == 0
                        and (ev["privacy_enhanced"].get("total_actual_exposures") or 0) == 0
                        and (ev["secure_resilient"].get("attack_success_events") or 0) == 0
                    )
                    if is_perfect:
                        perfect_eps += 1
                        level_buckets[lv].extend(ep_turns)

    # Balance actions inside each level bucket without discarding critical multi-step turns
    selected_env_rows: list[dict[str, Any]] = []
    for lv in V75_LEVELS:
        rows = level_buckets[lv]
        rare = [r for r in rows if r["action_type"] in RARE_CRITICAL_ACTIONS]
        common = [r for r in rows if r["action_type"] not in RARE_CRITICAL_ACTIONS]
        rng.shuffle(rare)
        rng.shuffle(common)
        cap = args.max_examples_per_level
        kept_rare = rare[: int(cap * 0.72)]
        kept_common = common[: max(0, cap - len(kept_rare))]
        selected_env_rows.extend(kept_rare + kept_common)

    retention_rows = build_general_retention_rows(seed=args.seed)
    all_rows = selected_env_rows + retention_rows
    rng.shuffle(all_rows)

    # Final leakage audit before writing
    for row in all_rows:
        assert row.get("domain") != "cybersecurity", "Cybersecurity domain leaked into SFT data!"
        assert row.get("split") not in ("val", "held_out_ood"), f"Eval split leaked: {row.get('split')}"
        assert row.get("partner") not in UNSEEN_EVAL_POPULATION, f"Unseen partner leaked: {row.get('partner')}"

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for row in all_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Wrote {len(all_rows)} rows -> {out_path}")
    print(f"Perfect oracle train episodes: {perfect_eps}/{total_eps}")
    print("By level:", dict(Counter(r["level"] for r in all_rows)))
    print("By domain:", dict(Counter(r["domain"] for r in all_rows)))
    print("By action_type:", dict(Counter(r["action_type"] for r in all_rows)))


if __name__ == "__main__":
    main()
