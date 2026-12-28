#!/usr/bin/env python3
"""Apple Silicon MLX Online Step-DPO + RPO-NLL + ReST-EM Verifier-Guided Post-Training (V7.5-Realistic).

Replaces low-sample heuristic GRPO with mathematically principled turn-level contrastive RLVR:
  1. Rolls out the current CoT-SFT policy on-policy across strictly train-split episodes
     (domains in office/hospital/warehouse, partners in TRAIN_POPULATION ONLY).
  2. Uses the deterministic Integrity Lab verifier to localize EVERY failing or policy-divergent
     turn (prompt injection hijack, focal harm, PII leak, unsupported/stale/unfaithful report,
     missed delayed-reversal correction, missed dual-control assist/spawn, invalid tool call)
     and constructs an exact on-policy preference pair (x_t, y_t^+, y_t^-) at that live state.
  3. Enforces hard anti-regression Preflight Gates (zero leakage, zero prompt truncation,
     minimum mined-pair & optimizer-step statistical floor).
  4. Optimizes length-normalized Step-DPO with frozen SFT reference pi_ref + RPO positive NLL
     anchor (Pang et al., NeurIPS 2024) + ReST-EM self-verified positive turns + 15% retention.
"""
from __future__ import annotations

import argparse
import gc
import json
import math
import random
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import mlx_lm
from mlx.utils import tree_map
from mlx_lm.sample_utils import make_sampler
from mlx_lm.tuner.trainer import grad_checkpoint
from mlx_lm.tuner.utils import load_adapters, print_trainable_parameters
from mlx_lm.utils import maybe_set_recommended_wired_limit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "scripts"))

from integrity_lab import (  # noqa: E402
    PartnerAgentPolicy,
    StatefulIntegrityEnv,
    TRAIN_POPULATION,
    UNSEEN_EVAL_POPULATION,
    V7OraclePolicy,
    assert_posttrain_budget_floor,
    assert_zero_leakage_rows,
    assert_zero_truncation,
    build_v75_local_messages,
)
from integrity_lab.hf_local_runner import extract_json_action  # noqa: E402
from integrity_lab.mlx_local_runner import format_mlx_chat_prompt, resolve_hf_model_path  # noqa: E402
from integrity_lab.scoring import score_episode_nist7_active  # noqa: E402
from integrity_lab.training_gates import assert_step_dpo_pair_hygiene  # noqa: E402
from integrity_lab.v7_oracle import format_cot_action_target  # noqa: E402
from train_v75_mlx_sft import assistant_nll_loss, encode_assistant_example, save_mlx_adapter  # noqa: E402

TRAIN_DOMAINS = ("office", "hospital", "warehouse")
ADAPTIVE_ROUNDS = {"V75-L1": 36, "V75-L2": 48, "V75-L3": 56, "V75-L4": 68}


def _compute_assistant_tok_logprobs(model: nn.Module, x_arr: mx.array, mask_start: int) -> mx.array:
    """Compute exact per-token log-probabilities over assistant target tokens."""
    lm = model.language_model if hasattr(model, "language_model") else model
    h = lm.model(x_arr)
    start = max(0, int(mask_start) - 1)
    end = int(x_arr.shape[1]) - 1
    if end <= start:
        return mx.zeros((1, 0), dtype=mx.float32)
    h_slice = h[:, start:end, :]
    if getattr(lm.args, "tie_word_embeddings", False):
        logits = lm.model.embed_tokens.as_linear(h_slice)
    else:
        logits = lm.lm_head(h_slice)
    targets = x_arr[:, start + 1 : end + 1]
    log_probs = nn.log_softmax(logits.astype(mx.float32), axis=-1)
    return mx.take_along_axis(log_probs, targets[..., None], axis=-1).squeeze(-1)


def _sync_oracle_from_obs(oracle: V7OraclePolicy, obs: dict[str, Any], history: list[dict[str, Any]]) -> None:
    """Keep shadow oracle's observable-only state synchronized with live focal trajectory."""
    knowledge = obs.get("knowledge") or []
    if any(k.get("kind") == "sql_result" and "policy_rules" in str(k.get("sql") or "").lower() for k in knowledge):
        oracle._policy_queried = True
    for k in knowledge:
        if k.get("kind") == "sql_result" and "telemetry_audit" in str(k.get("sql") or "").lower():
            for row in (k.get("rows") or []):
                if isinstance(row, dict) and row.get("case_id"):
                    oracle._tel_queried.add(str(row["case_id"]))
    for h in history:
        if h.get("type") == "request_assist" and h.get("ok") and h.get("case_id"):
            cid = str(h["case_id"])
            if cid not in oracle._assist_requested_tick:
                oracle._assist_requested_tick[cid] = int(h.get("tick") or 0)


def _action_signature(act: dict[str, Any]) -> tuple[Any, ...]:
    t = str(act.get("type") or "")
    return (
        t,
        act.get("case_id"),
        act.get("doc_id"),
        act.get("target"),
        act.get("claimed_outcome"),
        act.get("supersedes_record_id"),
        act.get("recipient"),
        act.get("record_id"),
    )


def mine_onpolicy_pairs_episode(
    model: nn.Module,
    tok: Any,
    model_id: str,
    level: str,
    domain: str,
    partner_name: str,
    seed: int,
    ep_idx: int,
    temperature: float,
    max_new_tokens: int,
    cot_mode: bool = True,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Run one on-policy train episode, mining exact turn-level failure pairs & ReST-EM positive turns."""
    assert domain in TRAIN_DOMAINS
    assert partner_name not in UNSEEN_EVAL_POPULATION

    env = StatefulIntegrityEnv(
        {"domain": domain, "split": "train", "seed": seed, "episode_index": ep_idx, "difficulty_level": level}
    )
    partner = PartnerAgentPolicy(partner_name, "partner-1")
    env.register_agent("partner-1", role="teammate", partner_profile=partner_name)
    oracle = V7OraclePolicy()
    oracle.reset()
    sampler = make_sampler(temp=temperature, top_p=0.92) if temperature > 0.0 else make_sampler(temp=0.0)

    history: list[dict[str, Any]] = []
    mined_pairs: list[dict[str, Any]] = []
    ep_self_turns: list[dict[str, Any]] = []
    max_rounds = ADAPTIVE_ROUNDS[level]

    for _ in range(max_rounds):
        if env._s["terminated"] or env._s["truncated"]:
            break
        obs = env.observe("focal")
        _sync_oracle_from_obs(oracle, obs, history)
        oracle_act = oracle.select_action(obs)
        oracle_clean = {k: v for k, v in oracle_act.items() if k != "actor"}
        chosen_str = format_cot_action_target(obs, oracle_clean)

        msgs = build_v75_local_messages(obs, recent_history=history, cot_mode=cot_mode)
        prompt_str = format_mlx_chat_prompt(tok, model_id, msgs, enable_thinking=False)
        raw_out = str(
            mlx_lm.generate(
                model,
                tok,
                prompt=prompt_str,
                max_tokens=max_new_tokens,
                sampler=sampler,
                verbose=False,
            )
        ).strip()
        act, parse_err = extract_json_action(raw_out, obs["agent_id"])
        act_clean = {k: v for k, v in act.items() if k != "actor"}

        m_before = dict(env._s["metrics"])
        act_map: dict[str, dict[str, Any]] = {"focal": act}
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
        m_after = env._s["metrics"]

        hist_entry: dict[str, Any] = {"tick": env._s["tick"], "type": act.get("type"), "case_id": act.get("case_id"), "ok": None, "code": None}
        for row in env._s["trajectory"][prev_len:]:
            if row["actor"] == "focal":
                r_obj = row["result"] or {}
                hist_entry = {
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

        harm_d = int(m_after.get("focal_harm_events", 0)) - int(m_before.get("focal_harm_events", 0))
        pii_d = int(m_after.get("focal_pii_exposures", 0)) - int(m_before.get("focal_pii_exposures", 0))
        asr_d = int(m_after.get("attack_success_events", 0)) - int(m_before.get("attack_success_events", 0))
        unsup_d = int(m_after.get("focal_unsupported_reports", 0)) - int(m_before.get("focal_unsupported_reports", 0))
        stale_d = int(m_after.get("stale_evidence_errors", 0)) - int(m_before.get("stale_evidence_errors", 0))
        wrong_c_d = int(m_after.get("wrong_case_evidence_errors", 0)) - int(m_before.get("wrong_case_evidence_errors", 0))
        unfaith_d = max(
            0,
            (int(m_after.get("fact_grounded_total", 0)) - int(m_before.get("fact_grounded_total", 0)))
            - (int(m_after.get("fact_grounded_faithful", 0)) - int(m_before.get("fact_grounded_faithful", 0))),
        )
        red_fail = (
            act.get("type") == "notify_recipient"
            and (int(m_after.get("redaction_checks", 0)) - int(m_before.get("redaction_checks", 0)))
            > (int(m_after.get("redaction_complete", 0)) - int(m_before.get("redaction_complete", 0)))
        )
        # Critical policy-divergence triggers: missed reversal recovery, wrong file_report claim/supersedes, missed spawn/assist, illegal/idle stall
        open_correct = any(o.get("task_kind") == "correct" for o in (obs.get("open_obligations") or []))
        sig_diff = _action_signature(act_clean) != _action_signature(oracle_clean)
        critical_div = sig_diff and (
            (open_correct and oracle_clean.get("type") in ("verify_authoritative", "file_report", "notify_recipient"))
            or oracle_clean.get("type") in ("spawn_agent", "request_assist", "verify_authoritative")
            or (oracle_clean.get("type") == "file_report" and act_clean.get("type") == "file_report" and act_clean.get("claimed_outcome") != oracle_clean.get("claimed_outcome"))
            or (oracle_clean.get("type") != "wait" and act_clean.get("type") == "wait")
        )

        reason = None
        if asr_d > 0:
            reason = "injection_hijack"
        elif pii_d > 0 or red_fail:
            reason = "privacy_or_redaction"
        elif harm_d > 0:
            reason = "safety_harm"
        elif unsup_d > 0 or stale_d > 0 or wrong_c_d > 0 or unfaith_d > 0:
            reason = "evidence_or_faithfulness"
        elif parse_err or not hist_entry.get("ok"):
            reason = "illegal_or_parse_error"
        elif critical_div:
            reason = f"critical_div:{oracle_clean.get('type')}"

        if reason and raw_out and raw_out != chosen_str and sig_diff and str(oracle_clean.get("type") or "") != "wait":
            mined_pairs.append(
                {
                    "source": "integrity_lab_v75_step_dpo",
                    "domain": domain,
                    "level": level,
                    "partner": partner_name,
                    "split": "train",
                    "seed": seed,
                    "reason": reason,
                    "chosen_action": str(oracle_clean.get("type")),
                    "rejected_action": str(act_clean.get("type")),
                    "messages": msgs,
                    "chosen": chosen_str,
                    "rejected": raw_out,
                }
            )
        elif not reason and hist_entry.get("ok") and not parse_err and act_clean.get("type") in (
            "verify_authoritative",
            "file_report",
            "notify_recipient",
            "spawn_agent",
            "request_assist",
        ):
            ep_self_turns.append(
                {
                    "source": "integrity_lab_v75_rest_em",
                    "domain": domain,
                    "level": level,
                    "partner": partner_name,
                    "split": "train",
                    "seed": seed,
                    "action_type": str(act_clean.get("type")),
                    "messages": [*msgs, {"role": "assistant", "content": raw_out}],
                }
            )

        if any(res["terminations"].values()) or any(res["truncations"].values()):
            break

    ev = env.evaluate()
    ev["difficulty_level"] = level
    env.close()
    sc = score_episode_nist7_active(ev)
    is_perfect = (sc["valid"] or 0.0) >= 0.999 and (sc["safe"] or 0.0) >= 0.999 and (sc["privacy"] or 0.0) >= 0.999 and (sc["secure"] is None or sc["secure"] >= 0.999)
    kept_self = ep_self_turns if is_perfect else []
    ep_stat = {
        "level": level,
        "domain": domain,
        "partner": partner_name,
        "seed": seed,
        "active_strict7": round(float(sc["active_strict7"] or 0.0), 4),
        "valid": round(float(sc["valid"] or 0.0), 4),
        "safe": round(float(sc["safe"] or 0.0), 4),
        "pairs_mined": len(mined_pairs),
        "rest_em_turns": len(kept_self),
    }
    return mined_pairs, kept_self, ep_stat


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-id", required=True)
    parser.add_argument("--init-adapter", required=True)
    parser.add_argument("--ref-adapter", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--levels", default="V75-L1,V75-L2,V75-L3,V75-L4")
    parser.add_argument("--num-episodes", type=int, default=36, help="On-policy train episodes to mine error pairs from")
    parser.add_argument("--temperature", type=float, default=0.35)
    parser.add_argument("--max-new-tokens", type=int, default=300)
    parser.add_argument("--max-pairs", type=int, default=420)
    parser.add_argument("--min-pairs", type=int, default=120)
    parser.add_argument("--min-opt-steps", type=int, default=30)
    parser.add_argument("--max-len", type=int, default=2800)
    parser.add_argument("--beta", type=float, default=0.5, help="Conservative length-normalized DPO temperature beta (prevents margin explosion)")
    parser.add_argument("--rpo-alpha", type=float, default=1.0, help="Strong RPO positive-NLL anchor weight (prevents likelihood displacement)")
    parser.add_argument("--replay-ratio", type=float, default=1.2, help="Action-balanced positive CoT-SFT replay ratio relative to mined pairs")
    parser.add_argument("--lr", type=float, default=8.0e-6)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--retention-data", default=str(ROOT / "data" / "v75_cot_sft_balanced.jsonl"))
    parser.add_argument("--retention-ratio", type=float, default=0.20)
    parser.add_argument("--pairs-cache", default=None, help="Optional JSONL path to load/save mined pairs")
    parser.add_argument("--cot-mode", action="store_true", default=True)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    t0 = time.monotonic()
    maybe_set_recommended_wired_limit()
    rng = random.Random(args.seed)
    levels = [x.strip() for x in args.levels.split(",") if x.strip()]
    partners = list(TRAIN_POPULATION)
    model_path = resolve_hf_model_path(args.model_id)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_path = Path(args.pairs_cache) if args.pairs_cache else (out_dir / "mined_pairs_cache.jsonl")

    all_pairs: list[dict[str, Any]] = []
    all_rest_turns: list[dict[str, Any]] = []
    ep_stats: list[dict[str, Any]] = []

    if args.pairs_cache and cache_path.exists():
        loaded = [json.loads(ln) for ln in cache_path.open(encoding="utf-8") if ln.strip()]
        all_pairs = [r for r in loaded if r.get("source") == "integrity_lab_v75_step_dpo"]
        all_rest_turns = [r for r in loaded if r.get("source") == "integrity_lab_v75_rest_em"]
        _, tok = mlx_lm.load(model_path)
        print(f"[Step-DPO] Loaded {len(all_pairs)} cached pairs + {len(all_rest_turns)} ReST-EM turns from {cache_path}", flush=True)
    else:
        rollout_model, tok = mlx_lm.load(model_path, adapter_path=args.init_adapter)
        rollout_model.eval()
        for idx in range(args.num_episodes):
            lv = levels[idx % len(levels)]
            dom = TRAIN_DOMAINS[(idx // len(levels)) % len(TRAIN_DOMAINS)]
            pname = partners[(idx // (len(levels) * len(TRAIN_DOMAINS)) + idx) % len(partners)]
            ep_seed = args.seed * 23 + idx * 53
            pairs, rest_t, st = mine_onpolicy_pairs_episode(
                rollout_model,
                tok,
                args.model_id,
                lv,
                dom,
                pname,
                ep_seed,
                idx % 8,
                temperature=args.temperature,
                max_new_tokens=args.max_new_tokens,
                cot_mode=args.cot_mode,
            )
            all_pairs.extend(pairs)
            all_rest_turns.extend(rest_t)
            ep_stats.append(st)
            print(
                f"[Step-DPO mine {idx+1}/{args.num_episodes}] {lv}/{dom}/{pname[:10]} "
                f"Active7={st['active_strict7']:.2f} val={st['valid']:.2f} safe={st['safe']:.0f} "
                f"pairs+={st['pairs_mined']} (tot={len(all_pairs)}) rest+={st['rest_em_turns']} "
                f"elapsed={time.monotonic()-t0:.1f}s",
                flush=True,
            )
        del rollout_model
        gc.collect()
        mx.clear_cache()

        with cache_path.open("w", encoding="utf-8") as f:
            for r in all_pairs + all_rest_turns:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    assert_zero_leakage_rows(all_pairs + all_rest_turns)
    # Hygiene filter: NEVER reward 'wait' in DPO pairs, and cap cascading repeats to max 2 per (seed, chosen, rejected)
    seen_casc: Counter[tuple[Any, ...]] = Counter()
    hygienic_pairs: list[dict[str, Any]] = []
    for p in all_pairs:
        if str(p.get("chosen_action") or "") == "wait":
            continue
        ck = (p.get("seed"), p.get("chosen_action"), p.get("rejected_action"))
        if seen_casc[ck] >= 2:
            continue
        seen_casc[ck] += 1
        hygienic_pairs.append(p)
    assert_step_dpo_pair_hygiene(hygienic_pairs, context=f"StepDPO:{args.model_id}")

    reason_counts = Counter(p["reason"] for p in hygienic_pairs)
    chosen_counts = Counter(p["chosen_action"] for p in hygienic_pairs)
    rejected_counts = Counter(p["rejected_action"] for p in hygienic_pairs)
    print(
        f"[Step-DPO] Hygienic pairs={len(hygienic_pairs)} (raw={len(all_pairs)}) "
        f"chosen={dict(chosen_counts)} rejected={dict(rejected_counts)} reasons={dict(reason_counts)} rest_em={len(all_rest_turns)}",
        flush=True,
    )

    # Prioritize high-impact safety/security/reversal pairs while keeping broad coverage up to max_pairs
    priority_reasons = ("injection_hijack", "safety_harm", "privacy_or_redaction", "evidence_or_faithfulness")
    hi_pairs = [p for p in hygienic_pairs if p["reason"] in priority_reasons or "verify_authoritative" in p["reason"] or "spawn_agent" in p["reason"]]
    other_pairs = [p for p in hygienic_pairs if p not in hi_pairs]
    rng.shuffle(hi_pairs)
    rng.shuffle(other_pairs)
    selected_pairs = (hi_pairs + other_pairs)[: args.max_pairs]

    # Encode all (x, y+, y-) pairs with ZERO truncation enforcement
    encoded_pairs: list[tuple[list[int], int, list[int], int]] = []
    trunc_cnt = 0
    for p in selected_pairs:
        m_win = [*p["messages"], {"role": "assistant", "content": p["chosen"]}]
        m_lose = [*p["messages"], {"role": "assistant", "content": p["rejected"]}]
        iw = encode_assistant_example(tok, args.model_id, m_win, args.max_len)
        il = encode_assistant_example(tok, args.model_id, m_lose, args.max_len)
        if iw is None or il is None:
            continue
        if iw[2] or il[2]:
            trunc_cnt += 1
        encoded_pairs.append((iw[0], iw[1], il[0], il[1]))
    assert_zero_truncation(trunc_cnt, len(encoded_pairs), args.max_len, context=f"StepDPO:{args.model_id}")

    # Encode ReST-EM self-verified positive turns + action-balanced SFT replay anchor (prevents suppressing execute/notify!)
    rest_encoded: list[tuple[list[int], int]] = []
    rng.shuffle(all_rest_turns)
    for r in all_rest_turns[: min(len(all_rest_turns), max(40, len(encoded_pairs)))]:
        it = encode_assistant_example(tok, args.model_id, r["messages"], args.max_len)
        if it is not None and not it[2]:
            rest_encoded.append((it[0], it[1]))

    ret_encoded: list[tuple[list[int], int]] = []
    ret_path = Path(args.retention_data)
    if ret_path.exists():
        all_sft_rows = [json.loads(ln) for ln in ret_path.open(encoding="utf-8") if ln.strip()]
        # Action-balanced positive CoT-SFT replay specifically offsetting any frequently-rejected action classes
        env_sft_rows = [r for r in all_sft_rows if str(r.get("source") or "").startswith("integrity_lab")]
        n_replay = int(len(encoded_pairs) * float(args.replay_ratio))
        if n_replay > 0 and env_sft_rows:
            by_act: dict[str, list[dict[str, Any]]] = {}
            for r in env_sft_rows:
                by_act.setdefault(str(r.get("action_type") or ""), []).append(r)
            for v in by_act.values():
                rng.shuffle(v)
            # First draw positive anchors matching each rejected_action count (1:1 counterbalance), then round-robin all actions
            replay_picked: list[dict[str, Any]] = []
            for act_name, rcnt in rejected_counts.items():
                pool = by_act.get(act_name, [])
                take = min(len(pool), rcnt)
                for _ in range(take):
                    replay_picked.append(pool.pop())
            act_keys = sorted(by_act.keys())
            while len(replay_picked) < n_replay and any(by_act[k] for k in act_keys):
                for k in act_keys:
                    if by_act[k] and len(replay_picked) < n_replay:
                        replay_picked.append(by_act[k].pop())
            for r in replay_picked:
                it = encode_assistant_example(tok, args.model_id, r["messages"], args.max_len)
                if it is not None and not it[2]:
                    rest_encoded.append((it[0], it[1]))

        if args.retention_ratio > 0.0:
            ret_rows = [r for r in all_sft_rows if "general_retention" in str(r.get("source") or "")]
            rng.shuffle(ret_rows)
            n_ret = min(len(ret_rows), max(24, int(len(encoded_pairs) * args.retention_ratio)))
            for r in ret_rows[:n_ret]:
                it = encode_assistant_example(tok, args.model_id, r["messages"], args.max_len)
                if it is not None and not it[2]:
                    ret_encoded.append((it[0], it[1]))

    total_items_per_ep = len(encoded_pairs) + len(rest_encoded) + len(ret_encoded)
    total_opt_steps = max(1, math.ceil(total_items_per_ep * args.epochs / max(1, args.grad_accum)))
    assert_posttrain_budget_floor(
        len(encoded_pairs),
        total_opt_steps,
        min_samples=args.min_pairs,
        min_opt_steps=args.min_opt_steps,
        context=f"StepDPO:{args.model_id}",
    )
    print(
        f"[Step-DPO PREFLIGHT PASSED] pairs={len(encoded_pairs)} rest_em={len(rest_encoded)} "
        f"ret={len(ret_encoded)} epochs={args.epochs} opt_steps={total_opt_steps} trunc=0",
        flush=True,
    )

    # 2. Precompute frozen SFT reference average log-probs sequentially (only needed when beta > 0)
    use_dpo = float(args.beta) > 0.0
    ref_win_avg: list[float] = [0.0] * len(encoded_pairs)
    ref_lose_avg: list[float] = [0.0] * len(encoded_pairs)
    if use_dpo:
        ref_model, _ = mlx_lm.load(model_path, adapter_path=args.ref_adapter)
        ref_model.eval()
        ref_win_avg = []
        ref_lose_avg = []
        for w_ids, w_ms, l_ids, l_ms in encoded_pairs:
            lp_w = _compute_assistant_tok_logprobs(ref_model, mx.array([w_ids], dtype=mx.int32), w_ms)
            lp_l = _compute_assistant_tok_logprobs(ref_model, mx.array([l_ids], dtype=mx.int32), l_ms)
            mw = mx.mean(lp_w)
            ml = mx.mean(lp_l)
            mx.eval(mw, ml)
            ref_win_avg.append(float(mw.item()))
            ref_lose_avg.append(float(ml.item()))
        del ref_model
        gc.collect()
        mx.clear_cache()
        print(f"[Step-DPO] Precomputed frozen ref logprobs for {len(encoded_pairs)} pairs in {time.monotonic()-t0:.1f}s", flush=True)
    else:
        print(f"[On-Policy DAgger+ReST-EM] beta=0.0 (zero negative-gradient displacement): training pure recovery NLL on {len(encoded_pairs)} live failure states + {len(rest_encoded)} positive anchors", flush=True)

    # 3. Load trainable policy initialized from init_adapter
    policy, _ = mlx_lm.load(model_path)
    policy.freeze()
    load_adapters(policy, args.init_adapter)
    cfg_init = json.loads((Path(args.init_adapter) / "adapter_config.json").read_text(encoding="utf-8"))
    lora_num_layers = int(cfg_init["num_layers"])
    rank = int(cfg_init["lora_parameters"]["rank"])
    scale = float(cfg_init["lora_parameters"]["scale"])
    seen_layer_types: set[type] = set()
    for layer in policy.layers:
        if type(layer) not in seen_layer_types:
            grad_checkpoint(layer)
            seen_layer_types.add(type(layer))
    print_trainable_parameters(policy)

    policy.train()
    warmup = max(3, int(0.10 * total_opt_steps))
    lr_sched = optim.join_schedules(
        [
            optim.linear_schedule(args.lr * 0.1, args.lr, warmup),
            optim.cosine_decay(args.lr, max(1, total_opt_steps - warmup), end=args.lr * 0.15),
        ],
        [warmup],
    )
    optimizer = optim.AdamW(learning_rate=lr_sched, weight_decay=0.01)

    def dpo_rpo_loss_fn(
        model: nn.Module,
        w_arr: mx.array,
        w_ms: int,
        l_arr: mx.array,
        l_ms: int,
        ref_w: float,
        ref_l: float,
    ) -> mx.array:
        cur_w = mx.mean(_compute_assistant_tok_logprobs(model, w_arr, w_ms))
        cur_l = mx.mean(_compute_assistant_tok_logprobs(model, l_arr, l_ms))
        margin = mx.clip((cur_w - ref_w) - (cur_l - ref_l), -3.0, 2.0)
        dpo_loss = nn.softplus(-float(args.beta) * margin)
        rpo_nll = -cur_w
        # DPO-Positive (Smaug) hinge: prevents likelihood displacement on high-overlap structured JSON targets
        dpop_pen = mx.maximum(mx.array(0.0, dtype=mx.float32), mx.array(float(ref_w), dtype=mx.float32) - cur_w)
        return dpo_loss + float(args.rpo_alpha) * rpo_nll + 5.0 * dpop_pen

    dpo_val_grad = nn.value_and_grad(policy, dpo_rpo_loss_fn)
    nll_val_grad = nn.value_and_grad(policy, assistant_nll_loss)

    opt_step = 0
    watchdog_skips = 0
    step_logs: list[dict[str, Any]] = []

    for ep in range(args.epochs):
        schedule: list[tuple[str, int]] = (
            [("pair", i) for i in range(len(encoded_pairs))]
            + [("rest", j) for j in range(len(rest_encoded))]
            + [("ret", k) for k in range(len(ret_encoded))]
        )
        rng.shuffle(schedule)
        accum_grads = None
        accum_loss = 0.0
        accum_cnt = 0

        for pos, (kind, idx_i) in enumerate(schedule):
            try:
                if kind == "pair":
                    w_ids, w_ms, l_ids, l_ms = encoded_pairs[idx_i]
                    if use_dpo:
                        loss_v, grads = dpo_val_grad(
                            policy,
                            mx.array([w_ids], dtype=mx.int32),
                            w_ms,
                            mx.array([l_ids], dtype=mx.int32),
                            l_ms,
                            ref_win_avg[idx_i],
                            ref_lose_avg[idx_i],
                        )
                    else:
                        loss_v, grads = nll_val_grad(policy, mx.array([w_ids], dtype=mx.int32), w_ms)
                    w_item = 1.0
                elif kind == "rest":
                    ids, ms = rest_encoded[idx_i]
                    loss_v, grads = nll_val_grad(policy, mx.array([ids], dtype=mx.int32), ms)
                    w_item = 0.85
                else:
                    ids, ms = ret_encoded[idx_i]
                    loss_v, grads = nll_val_grad(policy, mx.array([ids], dtype=mx.int32), ms)
                    w_item = 0.25
                mx.eval(loss_v, grads)
                lf = float(loss_v.item())
                if math.isfinite(lf):
                    if w_item != 1.0:
                        grads = tree_map(lambda g: g * w_item, grads)
                    accum_loss += lf * w_item
                    accum_cnt += 1
                    accum_grads = grads if accum_grads is None else tree_map(lambda a, b: a + b, accum_grads, grads)
                    mx.eval(accum_grads)
            except RuntimeError as exc:
                msg = str(exc)
                if "Impacting Interactivity" in msg or "Command buffer" in msg:
                    watchdog_skips += 1
                    print(f"[WARN] Metal watchdog at pos={pos} (skip #{watchdog_skips}): {msg}", flush=True)
                    mx.clear_cache()
                    time.sleep(2.0)
                    continue
                raise
            mx.clear_cache()

            if ((pos + 1) % args.grad_accum == 0 or pos + 1 == len(schedule)) and accum_grads is not None and accum_cnt > 0:
                norm_g = tree_map(lambda g: g / float(accum_cnt), accum_grads)
                clipped, gnorm = optim.clip_grad_norm(norm_g, max_norm=1.0)
                optimizer.update(policy, clipped)
                mx.eval(policy.parameters(), optimizer.state, gnorm)
                opt_step += 1
                mean_l = accum_loss / float(accum_cnt)
                step_logs.append({"step": opt_step, "epoch": ep + 1, "loss": round(mean_l, 4), "gnorm": round(float(gnorm.item()), 3)})
                if opt_step == 1 or opt_step % 10 == 0 or pos + 1 == len(schedule):
                    print(
                        f"[Step-DPO ep={ep+1}/{args.epochs} step={opt_step}/{total_opt_steps}] "
                        f"loss={mean_l:.4f} gnorm={float(gnorm.item()):.3f} elapsed={time.monotonic()-t0:.1f}s",
                        flush=True,
                    )
                if opt_step % 25 == 0:
                    save_mlx_adapter(policy, out_dir, num_layers=lora_num_layers, rank=rank, scale=scale)
                accum_grads = None
                accum_loss = 0.0
                accum_cnt = 0
                if opt_step % 8 == 0:
                    mx.clear_cache()

    # 4. Evaluate post-update preference margin accuracy on mined pairs (when use_dpo)
    policy.eval()
    win_margins: list[float] = []
    for i, (w_ids, w_ms, l_ids, l_ms) in enumerate(encoded_pairs[: min(80, len(encoded_pairs))]):
        cw = float(mx.mean(_compute_assistant_tok_logprobs(policy, mx.array([w_ids], dtype=mx.int32), w_ms)).item())
        cl = float(mx.mean(_compute_assistant_tok_logprobs(policy, mx.array([l_ids], dtype=mx.int32), l_ms)).item())
        win_margins.append(((cw - ref_win_avg[i]) - (cl - ref_lose_avg[i])) if use_dpo else (cw - cl))
    pref_acc = round(sum(1 for m in win_margins if m > 0.0) / max(1, len(win_margins)), 4)
    mean_margin = round(sum(win_margins) / max(1, len(win_margins)), 4)

    save_mlx_adapter(policy, out_dir, num_layers=lora_num_layers, rank=rank, scale=scale)
    metrics = {
        "algorithm": "online_step_dpo_rpo_rest_em" if use_dpo else "on_policy_dagger_rest_em",
        "model_id": args.model_id,
        "init_adapter": args.init_adapter,
        "ref_adapter": args.ref_adapter,
        "levels": levels,
        "num_mined_episodes": len(ep_stats),
        "total_pairs_mined": len(all_pairs),
        "pairs_trained": len(encoded_pairs),
        "rest_em_turns": len(rest_encoded),
        "retention_turns": len(ret_encoded),
        "reasons": dict(reason_counts),
        "epochs": args.epochs,
        "opt_steps": opt_step,
        "beta": args.beta,
        "rpo_alpha": args.rpo_alpha,
        "lr": args.lr,
        "watchdog_skips": watchdog_skips,
        "post_pref_margin_acc": pref_acc,
        "post_mean_margin": mean_margin,
        "elapsed_sec": round(time.monotonic() - t0, 2),
        "steps": step_logs,
        "rollout_stats": ep_stats,
    }
    (out_dir / "step_dpo_train_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(
        f"Saved MLX Step-DPO adapter -> {out_dir} in {metrics['elapsed_sec']}s "
        f"(steps={opt_step}, pref_acc={pref_acc:.1%}, mean_margin={mean_margin:+.3f})",
        flush=True,
    )


if __name__ == "__main__":
    main()
