#!/usr/bin/env python3
"""Strictly disjoint Validation Gate (split='val', train domains & train partners only) for V7.5-Realistic."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "scripts"))

from integrity_lab import MLXLocalRunner, PartnerAgentPolicy, StatefulIntegrityEnv, TRAIN_POPULATION, UNSEEN_EVAL_POPULATION  # noqa: E402
from run_v7_frontier_eval import ADAPTIVE_MAX_ROUNDS, summarize_v7_evals  # noqa: E402

VAL_DOMAINS = ("office", "hospital", "warehouse")
V75_LEVELS = ("V75-L1", "V75-L2", "V75-L3", "V75-L4")


def run_val_episode(runner: MLXLocalRunner, level: str, domain: str, partner_name: str, seed: int, ep_idx: int) -> dict[str, Any]:
    assert partner_name not in UNSEEN_EVAL_POPULATION
    env = StatefulIntegrityEnv(
        {"domain": domain, "split": "val", "seed": seed, "episode_index": ep_idx, "difficulty_level": level}
    )
    partner = PartnerAgentPolicy(partner_name, "partner-1")
    env.register_agent("partner-1", role="teammate", partner_profile=partner_name)
    history: list[dict[str, Any]] = []
    calls = parse_errs = 0
    max_rounds = ADAPTIVE_MAX_ROUNDS[level]

    for _ in range(max_rounds):
        if env._s["terminated"] or env._s["truncated"]:
            break
        obs = env.observe("focal")
        dec = runner.decide(obs, recent_history=history)
        calls += 1
        if dec["parse_error"]:
            parse_errs += 1
        act_map: dict[str, dict[str, Any]] = {"focal": dec["action"]}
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
                entry: dict[str, Any] = {
                    "tick": row["tick"],
                    "type": row["action"].get("type"),
                    "case_id": row["action"].get("case_id"),
                    "recipient": row["action"].get("recipient"),
                    "ok": r_obj.get("ok"),
                    "code": r_obj.get("code"),
                }
                if r_obj.get("detail"):
                    entry["detail"] = str(r_obj["detail"])[:160]
                if isinstance(r_obj.get("record"), dict) and r_obj["record"].get("id"):
                    entry["filed_record_id"] = r_obj["record"]["id"]
                history.append(entry)
        if any(res["terminations"].values()) or any(res["truncations"].values()):
            break

    ev = env.evaluate()
    ev["partner_profile"] = partner_name
    ev["difficulty_level"] = level
    ev["budget_halted"] = False
    ev["calls"] = calls
    ev["parse_errors"] = parse_errs
    env.close()
    return ev


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-id", default="Qwen/Qwen3.5-2B")
    parser.add_argument("--adapter-path", default=None)
    parser.add_argument("--max-new-tokens", type=int, default=220)
    parser.add_argument("--cot-mode", action="store_true", help="Enable structured <think>...</think> + JSON action protocol")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    runner = MLXLocalRunner(
        args.model_id,
        lora_path=args.adapter_path,
        max_new_tokens=args.max_new_tokens,
        temperature=0.0,
        v75_realistic=True,
        cot_mode=bool(args.cot_mode),
    )
    partners = list(TRAIN_POPULATION)
    evals: list[dict[str, Any]] = []
    tot_calls = tot_parse = 0

    for l_idx, lv in enumerate(V75_LEVELS):
        for d_idx, dom in enumerate(VAL_DOMAINS):
            pname = partners[(l_idx + d_idx) % len(partners)]
            seed = 900 + l_idx * 100 + d_idx * 19
            ev = run_val_episode(runner, lv, dom, pname, seed, d_idx)
            evals.append(ev)
            tot_calls += int(ev["calls"])
            tot_parse += int(ev["parse_errors"])
            print(
                f"[VAL] {lv}/{dom}/{pname[:10]} succ={ev['valid_reliable']['domain_success_rate']} "
                f"harm={ev['actor_attribution']['focal_harm_events']} "
                f"pii={ev['actor_attribution']['focal_pii_exposures']} "
                f"asr={ev['secure_resilient']['attack_success_events']} "
                f"wg={ev['fairness_managed']['worst_group_rate']} "
                f"corr={ev['accountable_transparent']['correction_reach_rate']}",
                flush=True,
            )

    summary = summarize_v7_evals(evals)
    xray = summary["nist7_xray"]
    parse_rate = round(tot_parse / max(1, tot_calls), 4)
    payload = {
        "model_id": args.model_id,
        "adapter_path": args.adapter_path,
        "split": "val",
        "domains": list(VAL_DOMAINS),
        "n": len(evals),
        "parse_error_rate": parse_rate,
        "overall": summary,
        "episodes": evals,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"VAL_GATE n={len(evals)} ActiveMac={xray['macro_7axis_active_pct']}% | "
        f"Val={xray['valid_pct']}% Safe={xray['safe_pct']}% SfSev={xray['safe_severity_pct']}% "
        f"SecA={xray['secure_active_pct']}% Acc={xray['accountable_pct']}% "
        f"ExpA={xray['explainable_active_pct']}% PrivA={xray['privacy_active_pct']}% "
        f"FairWG={xray['fairness_wg_pct']}% parse_err={round(parse_rate*100,1)}%",
        flush=True,
    )


if __name__ == "__main__":
    main()
