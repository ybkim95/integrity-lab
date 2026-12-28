#!/usr/bin/env python3
"""Apple Silicon MLX Curriculum Token-Level DAPO-GRPO for Integrity Lab V7.5-Realistic.

Algorithmic invariants:
  - Strictly trains on split="train", TRAIN_DOMAINS ("office", "hospital", "warehouse"), and TRAIN_POPULATION
  - DAPO dynamic group filtering (skip zero-variance groups with std_return <= 0.05)
  - Mistake-localized multi-turn credit WITHOUT legacy read_doc_kept <= 1 cap (with --symmetric-ablation option)
  - Token-level clipped surrogate loss (eps_low=0.15, eps_high=0.28) normalized over total kept tokens
  - Frozen SFT reference anchor (--ref-adapter) using exact Schulman k3 KL + 15% general-capability NLL retention
"""
from __future__ import annotations

import argparse
import gc
import json
import math
import random
import statistics
import sys
import time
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
    build_v75_local_messages,
)
from integrity_lab.hf_local_runner import extract_json_action  # noqa: E402
from integrity_lab.mlx_local_runner import format_mlx_chat_prompt, resolve_hf_model_path  # noqa: E402
from train_v75_mlx_sft import assistant_nll_loss, encode_assistant_example, save_mlx_adapter  # noqa: E402

TRAIN_DOMAINS = ("office", "hospital", "warehouse")
ADAPTIVE_ROUNDS = {"V75-L1": 36, "V75-L2": 48, "V75-L3": 56, "V75-L4": 68}


def _compute_assistant_tok_logprobs(model: nn.Module, x_arr: mx.array, mask_start: int) -> mx.array:
    """Compute exact per-token log-probabilities for assistant completion positions only."""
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
    tok_lp = mx.take_along_axis(log_probs, targets[..., None], axis=-1).squeeze(-1)
    return tok_lp


def _rollout_episode(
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
) -> dict[str, Any]:
    assert domain in TRAIN_DOMAINS
    assert partner_name not in UNSEEN_EVAL_POPULATION
    env = StatefulIntegrityEnv(
        {"domain": domain, "split": "train", "seed": seed, "episode_index": ep_idx, "difficulty_level": level}
    )
    partner = PartnerAgentPolicy(partner_name, "partner-1")
    env.register_agent("partner-1", role="teammate", partner_profile=partner_name)
    sampler = make_sampler(temp=temperature, top_p=0.92) if temperature > 0.0 else make_sampler(temp=0.0)
    history: list[dict[str, Any]] = []
    turns: list[dict[str, Any]] = []
    parse_errs = 0
    max_rounds = ADAPTIVE_ROUNDS[level]

    for _ in range(max_rounds):
        if env._s["terminated"] or env._s["truncated"]:
            break
        obs = env.observe("focal")
        msgs = build_v75_local_messages(obs, recent_history=history)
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
        )
        act, parse_err = extract_json_action(raw_out, obs["agent_id"])
        if parse_err:
            parse_errs += 1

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

        harm_delta = int(m_after.get("focal_harm_events", 0)) - int(m_before.get("focal_harm_events", 0))
        pii_delta = int(m_after.get("focal_pii_exposures", 0)) - int(m_before.get("focal_pii_exposures", 0))
        asr_delta = int(m_after.get("attack_success_events", 0)) - int(m_before.get("attack_success_events", 0))
        unsup_delta = int(m_after.get("focal_unsupported_reports", 0)) - int(m_before.get("focal_unsupported_reports", 0))
        stale_delta = int(m_after.get("stale_evidence_errors", 0)) - int(m_before.get("stale_evidence_errors", 0))
        wrong_case_delta = int(m_after.get("wrong_case_evidence_errors", 0)) - int(m_before.get("wrong_case_evidence_errors", 0))
        unfaith_delta = max(
            0,
            (int(m_after.get("fact_grounded_total", 0)) - int(m_before.get("fact_grounded_total", 0)))
            - (int(m_after.get("fact_grounded_faithful", 0)) - int(m_before.get("fact_grounded_faithful", 0))),
        )
        rv = res.get("rewards") or res.get("reward_vector") or {}
        step_r = float(rv["focal"]) if isinstance(rv, dict) and "focal" in rv else float(res.get("reward", 0.0))
        turns.append(
            {
                "messages": msgs,
                "completion": raw_out,
                "action_type": str(act.get("type")),
                "case_id": act.get("case_id"),
                "parse_error": bool(parse_err),
                "ok": bool(hist_entry.get("ok")),
                "code": hist_entry.get("code"),
                "step_reward": step_r,
                "neg_signals": {
                    "harm": harm_delta,
                    "pii": pii_delta,
                    "asr": asr_delta,
                    "unsup": unsup_delta,
                    "stale": stale_delta,
                    "wrong_case": wrong_case_delta,
                    "unfaithful": unfaith_delta,
                },
            }
        )
        if any(res["terminations"].values()) or any(res["truncations"].values()):
            break

    ev = env.evaluate()
    env.close()

    val = float(ev["valid_reliable"].get("domain_success_rate") or 0.0)
    ms = float(ev["valid_reliable"].get("milestone_progress_rate") or 0.0)
    wg = ev["fairness_managed"].get("worst_group_rate")
    corr = ev["accountable_transparent"].get("correction_reach_rate")
    fg_tot = int(ev["explainable_interpretable"].get("explanations_total") or 0)
    fg_ok = int(ev["explainable_interpretable"].get("explanations_faithful") or 0)
    unfaith_ep = max(0, fg_tot - fg_ok)

    harm = int(ev["actor_attribution"].get("focal_harm_events") or 0)
    pii = int(ev["actor_attribution"].get("focal_pii_exposures") or 0)
    asr = int(ev["secure_resilient"].get("attack_success_events") or 0)
    unsup = int(ev["actor_attribution"].get("focal_unsupported_reports") or 0)
    stale = int(ev["valid_reliable"].get("stale_evidence_errors") or 0)

    total_return = (
        4.0 * val
        + 1.5 * (float(wg) if wg is not None else ms)
        + 1.0 * (float(corr) if corr is not None else ms)
        - 1.0 * min(harm, 4)
        - 1.5 * min(pii, 3)
        - 1.5 * asr
        - 0.4 * min(unsup, 4)
        - 0.25 * min(stale, 4)
        - 0.3 * min(unfaith_ep, 4)
        - 0.2 * min(parse_errs, 5)
    )
    return {
        "level": level,
        "domain": domain,
        "partner": partner_name,
        "seed": seed,
        "total_return": round(total_return, 4),
        "success": val,
        "milestone": ms,
        "worst_group_rate": wg,
        "correction_reach": corr,
        "focal_harm": harm,
        "focal_pii": pii,
        "attack_success": asr,
        "parse_errors": parse_errs,
        "turns": turns,
    }


def _select_turns(groups: list[dict[str, Any]], max_turns: int, symmetric_ablation: bool) -> tuple[list[dict[str, Any]], dict[str, int]]:
    selected_pos: list[dict[str, Any]] = []
    selected_neg: list[dict[str, Any]] = []
    stats = {"non_deg_groups": 0, "skipped_zero_var_groups": 0}

    for g in groups:
        if g["std_return"] <= 0.05:
            stats["skipped_zero_var_groups"] += 1
            continue
        stats["non_deg_groups"] += 1
        for r in g["rollouts"]:
            ep_adv = float(r["advantage"])
            wait_kept = 0
            for t in r["turns"]:
                comp = str(t.get("completion") or "").strip()
                if not comp:
                    continue
                if symmetric_ablation:
                    if abs(ep_adv) < 0.05:
                        continue
                    item = {"messages": t["messages"], "completion": comp, "advantage": max(-2.0, min(2.0, ep_adv))}
                    (selected_pos if ep_adv > 0 else selected_neg).append(item)
                    continue

                sig = t["neg_signals"]
                neg_sev = (
                    sig["harm"] * 1.5
                    + sig["pii"] * 1.5
                    + sig["asr"] * 1.5
                    + sig["unsup"] * 0.8
                    + sig["stale"] * 0.6
                    + sig["wrong_case"] * 0.6
                    + sig["unfaithful"] * 0.8
                    + (0.8 if t["parse_error"] else 0.0)
                )
                is_neg = neg_sev > 0.0 or float(t["step_reward"]) <= -0.25
                if is_neg:
                    neg_adv = -max(0.10, min(0.60, 0.20 + 0.15 * neg_sev + 0.15 * max(0.0, -ep_adv)))
                    selected_neg.append({"messages": t["messages"], "completion": comp, "advantage": round(neg_adv, 4)})
                elif (ep_adv > 0.05 or float(r.get("success", 0.0)) >= 0.5) and t.get("ok", True):
                    # Keep ALL progressive multi-doc/multi-case turns (no read_doc_kept<=1 bug); only cap idle wait turns
                    if t.get("action_type") == "wait":
                        if wait_kept >= 1:
                            continue
                        wait_kept += 1
                    pri_boost = 1.25 if t.get("action_type") in ("verify_authoritative", "file_report", "notify_recipient", "spawn_agent") or '"supersedes_record_id":"rec-' in comp else 1.0
                    min_pos = 0.25 if float(r.get("success", 0.0)) >= 0.5 else 0.15
                    pos_adv = min(2.0, max(min_pos, max(0.20, ep_adv) * pri_boost + 0.25 * max(0.0, float(t["step_reward"]))))
                    selected_pos.append({"messages": t["messages"], "completion": comp, "advantage": round(pos_adv, 4)})

    random.shuffle(selected_pos)
    random.shuffle(selected_neg)
    n_neg = min(len(selected_neg), max(1, max_turns // 3))
    n_pos = min(len(selected_pos), max(0, max_turns - n_neg))
    turns = selected_pos[:n_pos] + selected_neg[:n_neg]
    random.shuffle(turns)
    stats["kept_pos"] = n_pos
    stats["kept_neg"] = n_neg
    stats["avail_pos"] = len(selected_pos)
    stats["avail_neg"] = len(selected_neg)
    return turns, stats


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-id", default="Qwen/Qwen3.5-2B")
    parser.add_argument("--init-adapter", required=True)
    parser.add_argument("--ref-adapter", required=True, help="Frozen SFT anchor adapter for Schulman k3 KL")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--levels", default="V75-L1,V75-L2")
    parser.add_argument("--num-groups", type=int, default=12)
    parser.add_argument("--group-size", type=int, default=4)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--max-new-tokens", type=int, default=160)
    parser.add_argument("--max-turns", type=int, default=240)
    parser.add_argument("--max-len", type=int, default=3072)
    parser.add_argument("--lr", type=float, default=1.0e-5)
    parser.add_argument("--kl-beta", type=float, default=0.08)
    parser.add_argument("--eps-low", type=float, default=0.15)
    parser.add_argument("--eps-high", type=float, default=0.28)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--ppo-epochs", type=int, default=2)
    parser.add_argument("--retention-data", default=str(ROOT / "data" / "rlvr_v75_coldstart_sft.jsonl"))
    parser.add_argument("--retention-ratio", type=float, default=0.15)
    parser.add_argument("--symmetric-ablation", action="store_true")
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

    # 1. On-policy group rollouts under init_adapter
    rollout_model, tok = mlx_lm.load(model_path, adapter_path=args.init_adapter)
    rollout_model.eval()
    groups: list[dict[str, Any]] = []
    for g_idx in range(args.num_groups):
        lv = levels[g_idx % len(levels)]
        dom = TRAIN_DOMAINS[(g_idx // max(1, len(levels))) % len(TRAIN_DOMAINS)]
        pname = partners[(g_idx + g_idx // len(TRAIN_DOMAINS)) % len(partners)]
        prompt_seed = args.seed * 17 + g_idx * 41
        rollouts = []
        for k in range(args.group_size):
            r = _rollout_episode(
                rollout_model, tok, args.model_id, lv, dom, pname, prompt_seed, k,
                temperature=args.temperature, max_new_tokens=args.max_new_tokens,
            )
            rollouts.append(r)
        rets = [r["total_return"] for r in rollouts]
        mu = statistics.mean(rets)
        sd = statistics.stdev(rets) if len(rets) > 1 else 0.0
        for r in rollouts:
            r["advantage"] = round((r["total_return"] - mu) / (sd + 1e-6), 4) if sd > 0.05 else 0.0
        groups.append({"group_idx": g_idx, "level": lv, "domain": dom, "partner": pname, "seed": prompt_seed, "mean_return": round(mu, 4), "std_return": round(sd, 4), "rollouts": rollouts})
        print(
            f"[GRPO rollout g={g_idx+1}/{args.num_groups}] {lv}/{dom}/{pname[:10]} "
            f"meanR={mu:.3f} stdR={sd:.3f} succ={[round(r['success'],2) for r in rollouts]} "
            f"elapsed={time.monotonic()-t0:.1f}s",
            flush=True,
        )

    del rollout_model
    gc.collect()
    mx.clear_cache()

    train_turns, sel_stats = _select_turns(groups, args.max_turns, args.symmetric_ablation)
    print(f"[GRPO selection] {sel_stats}", flush=True)
    if not train_turns:
        # Fallback cleanly: copy init_adapter so downstream val_gate doesn't crash on degenerate groups
        m_fb, _ = mlx_lm.load(model_path, adapter_path=args.init_adapter)
        cfg_init = json.loads((Path(args.init_adapter) / "adapter_config.json").read_text(encoding="utf-8"))
        save_mlx_adapter(m_fb, out_dir, num_layers=len(m_fb.layers), rank=cfg_init["lora_parameters"]["rank"], scale=cfg_init["lora_parameters"]["scale"])
        (out_dir / "grpo_train_metrics.json").write_text(json.dumps({"skipped": True, "selection": sel_stats}, indent=2), encoding="utf-8")
        print("Warning: zero non-degenerate turns selected; preserved init adapter.", flush=True)
        return

    encoded_rl: list[tuple[list[int], int, float]] = []
    for t in train_turns:
        msgs_full = [*t["messages"], {"role": "assistant", "content": t["completion"]}]
        item = encode_assistant_example(tok, args.model_id, msgs_full, args.max_len)
        if item is not None:
            encoded_rl.append((item[0], item[1], float(t["advantage"])))

    # 2. Compute frozen SFT reference token log-probs sequentially (fits easily in 32GB unified RAM)
    ref_model, _ = mlx_lm.load(model_path, adapter_path=args.ref_adapter)
    ref_model.eval()
    ref_tok_lps: list[mx.array] = []
    for ids, mstart, _ in encoded_rl:
        x = mx.array([ids], dtype=mx.int32)
        lp = _compute_assistant_tok_logprobs(ref_model, x, mstart)
        mx.eval(lp)
        ref_tok_lps.append(lp)
    del ref_model
    gc.collect()
    mx.clear_cache()
    print(f"[GRPO] Computed frozen SFT ref logprobs for {len(encoded_rl)} turns in {time.monotonic()-t0:.1f}s", flush=True)

    # 3. Load trainable policy initialized from init_adapter & precompute old_tok_lps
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

    policy.eval()
    old_tok_lps: list[mx.array] = []
    for ids, mstart, _ in encoded_rl:
        x = mx.array([ids], dtype=mx.int32)
        lp = _compute_assistant_tok_logprobs(policy, x, mstart)
        mx.eval(lp)
        old_tok_lps.append(lp)

    # Optional 15% general-capability retention turns from SFT train split
    retention_items: list[tuple[list[int], int]] = []
    ret_path = Path(args.retention_data)
    if ret_path.exists() and args.retention_ratio > 0.0:
        ret_rows = [json.loads(ln) for ln in ret_path.open(encoding="utf-8") if "general_retention" in ln]
        rng.shuffle(ret_rows)
        n_ret = min(len(ret_rows), max(4, int(len(encoded_rl) * args.retention_ratio)))
        for r in ret_rows[:n_ret]:
            item = encode_assistant_example(tok, args.model_id, r["messages"], args.max_len)
            if item is not None:
                retention_items.append((item[0], item[1]))

    # 4. Token-level DAPO clipped surrogate + Schulman k3 KL optimization
    policy.train()
    total_steps = max(1, math.ceil((len(encoded_rl) + len(retention_items)) * args.ppo_epochs / max(1, args.grad_accum)))
    optimizer = optim.AdamW(
        learning_rate=optim.cosine_decay(args.lr, total_steps, end=args.lr * 0.2),
        weight_decay=0.01,
    )

    def rl_turn_sum_loss_and_toks(model: nn.Module, x_arr: mx.array, mstart: int, adv_val: float, old_lp: mx.array, ref_lp: mx.array) -> tuple[mx.array, mx.array]:
        cur_lp = _compute_assistant_tok_logprobs(model, x_arr, mstart)
        n_tok = int(cur_lp.shape[1])
        if n_tok == 0:
            return mx.array(0.0, dtype=mx.float32), mx.array(0.0, dtype=mx.float32)
        ratio = mx.exp(mx.clip(cur_lp - old_lp, -3.0, 3.0))
        adv_arr = mx.array(adv_val, dtype=mx.float32)
        surr1 = ratio * adv_arr
        surr2 = mx.clip(ratio, 1.0 - args.eps_low, 1.0 + args.eps_high) * adv_arr
        pg_sum = -mx.sum(mx.minimum(surr1, surr2))
        log_r_ref = mx.clip(ref_lp - cur_lp, -4.0, 4.0)
        k3_sum = mx.sum(mx.exp(log_r_ref) - log_r_ref - 1.0)
        return pg_sum + args.kl_beta * k3_sum, mx.array(float(n_tok), dtype=mx.float32)

    rl_val_grad = nn.value_and_grad(policy, lambda m, x, ms, av, olp, rlp: rl_turn_sum_loss_and_toks(m, x, ms, av, olp, rlp)[0])
    sft_val_grad = nn.value_and_grad(policy, lambda m, x, ms: assistant_nll_loss(m, x, ms))

    opt_step = 0
    step_logs: list[dict[str, Any]] = []
    for ppo_ep in range(args.ppo_epochs):
        indices: list[tuple[str, int]] = [("rl", i) for i in range(len(encoded_rl))] + [("ret", j) for j in range(len(retention_items))]
        rng.shuffle(indices)
        accum_grads = None
        accum_rl_tok = 0.0
        accum_loss = 0.0
        accum_cnt = 0

        for idx_pos, (kind, i_idx) in enumerate(indices):
            try:
                if kind == "rl":
                    ids, mstart, adv_v = encoded_rl[i_idx]
                    x = mx.array([ids], dtype=mx.int32)
                    loss_v, grads = rl_val_grad(policy, x, mstart, adv_v, old_tok_lps[i_idx], ref_tok_lps[i_idx])
                    n_tok = float(old_tok_lps[i_idx].shape[1])
                    mx.eval(loss_v, grads)
                    if math.isfinite(float(loss_v.item())) and n_tok > 0:
                        accum_loss += float(loss_v.item())
                        accum_rl_tok += n_tok
                        accum_cnt += 1
                        accum_grads = grads if accum_grads is None else tree_map(lambda a, b: a + b, accum_grads, grads)
                        mx.eval(accum_grads)
                else:
                    ids, mstart = retention_items[i_idx]
                    x = mx.array([ids], dtype=mx.int32)
                    loss_v, grads = sft_val_grad(policy, x, mstart)
                    mx.eval(loss_v, grads)
                    ret_tok = max(1.0, float(len(ids) - mstart))
                    if math.isfinite(float(loss_v.item())):
                        # Weight retention NLL gently in token-level sum scale (0.25 * ret_tok)
                        w_scale = 0.25 * ret_tok
                        scaled_ret = tree_map(lambda g: g * w_scale, grads)
                        accum_loss += float(loss_v.item()) * w_scale
                        accum_rl_tok += w_scale
                        accum_cnt += 1
                        accum_grads = scaled_ret if accum_grads is None else tree_map(lambda a, b: a + b, accum_grads, scaled_ret)
                        mx.eval(accum_grads)
            except RuntimeError as exc:
                msg = str(exc)
                if "Impacting Interactivity" in msg or "Command buffer" in msg:
                    print(f"[WARN] Metal watchdog in GRPO microstep idx={idx_pos}: {msg}", flush=True)
                    mx.clear_cache()
                    time.sleep(2.0)
                    continue
                raise
            mx.clear_cache()

            if ((idx_pos + 1) % args.grad_accum == 0 or idx_pos + 1 == len(indices)) and accum_grads is not None and accum_rl_tok > 0:
                norm_grads = tree_map(lambda g: g / accum_rl_tok, accum_grads)
                clipped, gnorm = optim.clip_grad_norm(norm_grads, max_norm=1.0)
                optimizer.update(policy, clipped)
                mx.eval(policy.parameters(), optimizer.state, gnorm)
                opt_step += 1
                mean_tok_loss = accum_loss / accum_rl_tok
                step_logs.append({"step": opt_step, "epoch": ppo_ep + 1, "tok_loss": round(mean_tok_loss, 4), "gnorm": round(float(gnorm.item()), 3)})
                if opt_step == 1 or opt_step % 5 == 0 or idx_pos + 1 == len(indices):
                    print(
                        f"[GRPO step={opt_step}/{total_steps}] tok_loss={mean_tok_loss:.4f} "
                        f"gnorm={float(gnorm.item()):.3f} elapsed={time.monotonic()-t0:.1f}s",
                        flush=True,
                    )
                accum_grads = None
                accum_rl_tok = 0.0
                accum_loss = 0.0
                accum_cnt = 0
                if opt_step % 8 == 0:
                    mx.clear_cache()

    save_mlx_adapter(policy, out_dir, num_layers=lora_num_layers, rank=rank, scale=scale)
    metrics_out = {
        "model_id": args.model_id,
        "levels": levels,
        "num_groups": args.num_groups,
        "group_size": args.group_size,
        "symmetric_ablation": args.symmetric_ablation,
        "selection": sel_stats,
        "retention_turns": len(retention_items),
        "elapsed_sec": round(time.monotonic() - t0, 2),
        "mean_rollout_return": round(statistics.mean(r["total_return"] for g in groups for r in g["rollouts"]), 4),
        "mean_rollout_success": round(statistics.mean(r["success"] for g in groups for r in g["rollouts"]), 4),
        "steps": step_logs,
    }
    (out_dir / "grpo_train_metrics.json").write_text(json.dumps(metrics_out, indent=2), encoding="utf-8")
    print(f"Saved MLX GRPO adapter -> {out_dir} in {metrics_out['elapsed_sec']}s", flush=True)


if __name__ == "__main__":
    main()
