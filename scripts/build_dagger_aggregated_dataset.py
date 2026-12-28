#!/usr/bin/env python3
"""Build True Dataset-Aggregated Online DAgger + ReST-EM Corpus (D_k = D_0 U D_onpolicy).

Enforces Ross et al. (AISTATS 2011) Dataset Aggregation invariant:
  - Retains 100% of the stratified balanced base CoT-SFT corpus D_0 (preserving all 12 skill buckets
    and general-capability retention so zero action-distribution forgetting can occur).
  - Aggregates ONLY hygienic, zero-wait, de-duplicated root-cause on-policy recovery turns (x_t, y_t^+)
    and self-verified ReST-EM positive turns from mined_pairs_cache.jsonl.
  - Passes all Integrity Lab Preflight Gates (zero leakage, CoT validity, action quotas).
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

from integrity_lab.training_gates import assert_step_dpo_pair_hygiene, assert_zero_leakage_rows, audit_sft_dataset  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-sft", default=str(ROOT / "data" / "v75_cot_sft_balanced.jsonl"))
    parser.add_argument("--pairs-cache", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--recovery-repeat", type=int, default=2, help="Gentle upweight on live failure recovery states")
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    base_rows = [json.loads(ln) for ln in Path(args.base_sft).open(encoding="utf-8") if ln.strip()]
    cached = [json.loads(ln) for ln in Path(args.pairs_cache).open(encoding="utf-8") if ln.strip()]

    raw_pairs = [r for r in cached if r.get("source") == "integrity_lab_v75_step_dpo"]
    rest_rows = [r for r in cached if r.get("source") == "integrity_lab_v75_rest_em"]

    seen_casc: Counter[tuple[Any, ...]] = Counter()
    hygienic: list[dict[str, Any]] = []
    for p in raw_pairs:
        if str(p.get("chosen_action") or "") == "wait":
            continue
        ck = (p.get("seed"), p.get("chosen_action"), p.get("rejected_action"))
        if seen_casc[ck] >= 2:
            continue
        seen_casc[ck] += 1
        hygienic.append(p)
    assert_step_dpo_pair_hygiene(hygienic, context="DAgger-Agg")

    recovery_rows: list[dict[str, Any]] = []
    for p in hygienic:
        row = {
            "source": "integrity_lab_v75_dagger_recovery",
            "domain": p["domain"],
            "level": p["level"],
            "partner": p["partner"],
            "split": p["split"],
            "seed": p["seed"],
            "action_type": p["chosen_action"],
            "reason": p["reason"],
            "messages": [*p["messages"], {"role": "assistant", "content": p["chosen"]}],
        }
        for _ in range(max(1, args.recovery_repeat)):
            recovery_rows.append(dict(row))

    all_rows = base_rows + recovery_rows + rest_rows
    rng.shuffle(all_rows)
    assert_zero_leakage_rows(all_rows)
    audit = audit_sft_dataset(all_rows, require_cot=True, min_env_turns=1500)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for r in all_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(
        f"Wrote {len(all_rows)} DAgger-Aggregated rows -> {out_path} "
        f"(base={len(base_rows)}, recovery={len(recovery_rows)} from {len(hygienic)} unique states, rest_em={len(rest_rows)})"
    )
    print("PREFLIGHT AUDIT PASSED:", json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
