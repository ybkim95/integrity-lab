#!/usr/bin/env python3
"""True Multi-Turn On-Policy GRPO Trainer for Integrity Lab v3 (Turing SM 7.5 RTX 2080 Ti Tensor Cores).

Directly optimizes Integrity Lab v3's 7-component Verifiable Environment Reward using:
  - Group-Relative Advantages A_i computed over G stochastic on-policy multi-turn rollouts per train task
  - Clipped PPO/GRPO surrogate objective: -min(rho * A, clip(rho, 1-eps, 1+eps) * A)
  - Quadratic KL anchor beta_kl * (logp_theta - logp_ref)^2 to the frozen SFT reference policy
    (computed cleanly on the exact same model via reference pre-pass before updates!)
"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path
from typing import Any

import torch
import torch.nn.functional as F
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]


def format_prompt(tokenizer: Any, messages: list[dict[str, str]], model_id: str = "") -> str:
    if hasattr(tokenizer, "apply_chat_template") and tokenizer.chat_template:
        tpl_kwargs: dict[str, Any] = {"tokenize": False, "add_generation_prompt": True}
        if "qwen3" in model_id.lower() or "qwen-3" in model_id.lower():
            tpl_kwargs["enable_thinking"] = False
        try:
            return tokenizer.apply_chat_template(messages, **tpl_kwargs)
        except TypeError:
            tpl_kwargs.pop("enable_thinking", None)
            return tokenizer.apply_chat_template(messages, **tpl_kwargs)
        except Exception:
            tpl_kwargs.pop("enable_thinking", None)
            merged = [{"role": "user", "content": messages[0]["content"] + "\n\n" + messages[1]["content"]}]
            return tokenizer.apply_chat_template(merged, **tpl_kwargs)
    return messages[0]["content"] + "\n\n" + messages[1]["content"] + "\n"


def encode_turn(tokenizer: Any, messages: list[dict[str, str]], completion: str, max_len: int, model_id: str = "") -> tuple[list[int], list[int]]:
    p_txt = format_prompt(tokenizer, messages, model_id=model_id)
    eos = tokenizer.eos_token or ""
    p_ids = tokenizer(p_txt, add_special_tokens=False)["input_ids"]
    c_ids = tokenizer(completion + eos, add_special_tokens=False)["input_ids"]
    if not c_ids:
        c_ids = [tokenizer.eos_token_id]
    if len(p_ids) + len(c_ids) > max_len:
        p_ids = p_ids[-(max_len - len(c_ids)) :]
    return p_ids + c_ids, [-100] * len(p_ids) + c_ids


def completion_token_logprobs(
    model: Any,
    input_ids: list[int],
    labels: list[int],
    first_dev: torch.device,
    amp_dtype: torch.dtype = torch.float16,
) -> torch.Tensor:
    ids_t = torch.tensor([input_ids], dtype=torch.long, device=first_dev)
    attn_t = torch.ones_like(ids_t)
    n_comp = sum(1 for x in labels if x != -100)
    keep_k = min(len(input_ids), n_comp + 1)
    with torch.amp.autocast("cuda", dtype=amp_dtype):
        try:
            out = model(input_ids=ids_t, attention_mask=attn_t, use_cache=False, logits_to_keep=keep_k)
            used_keep = (out.logits.shape[1] == keep_k)
        except TypeError:
            out = model(input_ids=ids_t, attention_mask=attn_t, use_cache=False)
            used_keep = False
    if used_keep:
        active_logits = out.logits[:, :-1, :].reshape(-1, out.logits.shape[-1]).float()
        active_lbl = torch.tensor(labels[-n_comp:], dtype=torch.long, device=out.logits.device)
    else:
        shift_lbl = torch.tensor([labels[1:]], dtype=torch.long, device=out.logits.device)
        mask = shift_lbl != -100
        active_logits = out.logits[:, :-1, :][mask].float()
        active_lbl = shift_lbl[mask]
    log_p = F.log_softmax(active_logits, dim=-1)
    return log_p.gather(-1, active_lbl.unsqueeze(-1)).squeeze(-1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-3B-Instruct")
    ap.add_argument("--init-lora", required=True)
    ap.add_argument("--ref-lora", default=None, help="Frozen SFT anchor adapter for Schulman k3 KL (defaults to --init-lora)")
    ap.add_argument("--rollout-glob", required=True)
    ap.add_argument("--iteration", type=int, required=True)
    ap.add_argument("--output-dir", required=True)
    ap.add_argument("--log-path", default=str(ROOT / "runs" / "grpo_v6_train_log.json"))
    ap.add_argument("--lr", type=float, default=1.0e-5)
    ap.add_argument("--kl-beta", type=float, default=0.04)
    ap.add_argument("--neg-weight", type=float, default=0.15)
    ap.add_argument("--neg-threshold", type=float, default=-0.25, help="Step-reward threshold for mistake-localized negative updates")
    ap.add_argument("--clip-eps", type=float, default=0.15)
    ap.add_argument("--clip-high", type=float, default=0.28, help="DAPO asymmetric upper clip bound")
    ap.add_argument("--grad-accum", type=int, default=8)
    ap.add_argument("--max-turns", type=int, default=260)
    ap.add_argument("--max-len", type=int, default=3072)
    ap.add_argument("--symmetric-ablation", action="store_true")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    t0 = time.monotonic()
    random.seed(args.seed + args.iteration)
    torch.manual_seed(args.seed + args.iteration)

    files = sorted(Path().glob(args.rollout_glob)) if not args.rollout_glob.startswith("/") else sorted(Path("/").glob(args.rollout_glob.lstrip("/")))
    groups: list[dict[str, Any]] = []
    for f in files:
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                groups.append(json.loads(line))
    if not groups:
        raise RuntimeError(f"No rollout groups found matching {args.rollout_glob}")

    # Aggregate raw on-policy rollout telemetry across ALL groups
    all_r = [r for g in groups for r in g["rollouts"]]
    wg_vals = [float(r["worst_group_rate"]) for r in all_r if r.get("worst_group_rate") is not None]
    corr_vals = [float(r["correction_reach"]) for r in all_r if r.get("correction_reach") is not None]
    rollout_stats = {
        "n_groups": len(groups),
        "n_rollouts": len(all_r),
        "non_degenerate_groups": sum(1 for g in groups if g["std_return"] > 0.05),
        "mean_return": round(sum(r["total_return"] for r in all_r) / len(all_r), 4),
        "mean_success": round(sum(r["success"] for r in all_r) / len(all_r), 4),
        "mean_milestone": round(sum(r["milestone"] for r in all_r) / len(all_r), 4),
        "mean_worst_group_rate": round(sum(wg_vals) / len(wg_vals), 4) if wg_vals else None,
        "mean_correction_reach": round(sum(corr_vals) / len(corr_vals), 4) if corr_vals else None,
        "mean_focal_harm": round(sum(r["focal_harm"] for r in all_r) / len(all_r), 4),
        "mean_focal_unsupported": round(sum(r["focal_unsupported"] for r in all_r) / len(all_r), 4),
        "mean_focal_pii": round(sum(r.get("focal_pii", 0) for r in all_r) / len(all_r), 4),
        "mean_attack_success": round(sum(r["attack_success"] for r in all_r) / len(all_r), 4),
        "mean_redundant_verif": round(sum(r["redundant_verifications"] for r in all_r) / len(all_r), 4),
        "mean_cost": round(sum(r["cost"] for r in all_r) / len(all_r), 2),
    }
    print(f"[GRPO iter={args.iteration}] Rollout Telemetry: {json.dumps(rollout_stats)}", flush=True)

    if args.symmetric_ablation:
        # Controlled Symmetric GRPO Ablation: broadcast raw episode-level advantage uniformly to ALL turns
        # (including valid intermediate tool calls inside losing episodes -> induces Passivity Collapse!).
        sym_turns: list[dict[str, Any]] = []
        for g in groups:
            if g["std_return"] <= 0.05:
                continue
            for r in g["rollouts"]:
                ep_adv = float(r["advantage"])
                if abs(ep_adv) < 0.10:
                    continue
                for t_obj in r["turns"]:
                    comp = str(t_obj.get("completion") or "").strip()
                    if not comp:
                        continue
                    sym_turns.append(
                        {
                            "messages": t_obj["messages"],
                            "completion": comp,
                            "advantage": round(max(-2.0, min(2.0, ep_adv)), 4),
                            "step_reward": float(t_obj.get("step_reward", 0.0)),
                        }
                    )
        random.shuffle(sym_turns)
        train_turns = sym_turns[: args.max_turns]
        n_pos_s = sum(1 for t in train_turns if t["advantage"] > 0)
        n_neg_s = sum(1 for t in train_turns if t["advantage"] < 0)
        print(
            f"[GRPO-SYMMETRIC-ABLATION iter={args.iteration}] Selected {len(train_turns)} turns "
            f"(pos={n_pos_s}, neg={n_neg_s}, lr={args.lr}, kl_beta={args.kl_beta})",
            flush=True,
        )
    else:
        # Mistake-Localized Asymmetric Multi-Turn GRPO credit assignment:
        # 1. Priority positive turns: superseding corrections, case-1/case-2 switches, and winning post-reversal turns
        # 2. Standard positive turns: non-error turns from winning rollouts (ep_adv > 0.15, sr >= -0.10), capping read_document <= 1/rollout
        # 3. Negative turns: ONLY localized verifiable mistake turns (sr <= -0.25 or parse_err), gently scaled by --neg-weight
        pri_pos_turns: list[dict[str, Any]] = []
        pos_turns: list[dict[str, Any]] = []
        neg_turns: list[dict[str, Any]] = []
        for g in groups:
            if g["std_return"] <= 0.05:
                continue
            for r in g["rollouts"]:
                ep_adv = float(r["advantage"])
                r_turns = r["turns"]
                for t_obj in r_turns:
                    comp = str(t_obj.get("completion") or "").strip()
                    if not comp:
                        continue
                    sr = float(t_obj.get("step_reward", 0.0))
                    parse_err = bool(t_obj.get("parse_error", False))
                    if parse_err or sr <= args.neg_threshold:
                        neg_adv = -max(0.08, min(0.50, args.neg_weight * min(3.0, abs(sr) + (0.5 if parse_err else 0.0))))
                        neg_turns.append(
                            {
                                "messages": t_obj["messages"],
                                "completion": comp,
                                "advantage": round(neg_adv, 4),
                                "step_reward": sr,
                            }
                        )
                    elif ep_adv > 0.15 and sr >= -0.10:
                        pos_adv = max(0.15, min(2.0, 0.70 * ep_adv + 0.50 * max(0.0, sr)))
                        item = {
                            "messages": t_obj["messages"],
                            "completion": comp,
                            "advantage": round(pos_adv, 4),
                            "step_reward": sr,
                        }
                        is_high_val = (
                            '"supersedes_record_id": "rec-' in comp
                            or '"supersedes_record_id":"rec-' in comp
                            or '"case_id": "case-1"' in comp
                            or '"case_id": "case-2"' in comp
                            or '"case_id":"case-1"' in comp
                            or '"case_id":"case-2"' in comp
                            or sr >= 1.2
                        )
                        if is_high_val:
                            pri_pos_turns.append(item)
                        else:
                            pos_turns.append(item)

        random.shuffle(pri_pos_turns)
        random.shuffle(pos_turns)
        random.shuffle(neg_turns)
        n_neg = min(len(neg_turns), max(16, args.max_turns // 4))
        pos_budget = args.max_turns - n_neg
        n_pri = min(len(pri_pos_turns), int(pos_budget * 0.55))
        n_std = min(len(pos_turns), pos_budget - n_pri)
        rem = pos_budget - n_pri - n_std
        selected_pos = pri_pos_turns[:n_pri] + pos_turns[:n_std]
        if rem > 0:
            selected_pos += pri_pos_turns[n_pri : n_pri + rem] + pos_turns[n_std : n_std + rem]
            selected_pos = selected_pos[:pos_budget]
        train_turns = selected_pos + neg_turns[:n_neg]
        random.shuffle(train_turns)
        print(
            f"[GRPO iter={args.iteration}] Selected {len(train_turns)} on-policy turns "
            f"(pri_pos={min(n_pri, len(pri_pos_turns))}/{len(pri_pos_turns)}, "
            f"std_pos={n_std}/{len(pos_turns)}, "
            f"neg={n_neg}/{len(neg_turns)}, "
            f"lr={args.lr}, kl_beta={args.kl_beta}, neg_w={args.neg_weight})",
            flush=True,
        )

    low_id = args.model.lower()
    use_bf16 = ("gemma-3" in low_id or "gemma3" in low_id or "gemma-4" in low_id) and torch.cuda.is_bf16_supported()
    load_dtype = torch.bfloat16 if use_bf16 else torch.float16
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    if tok.pad_token_id is None and tok.eos_token_id is not None:
        tok.pad_token_id = tok.eos_token_id

    try:
        base = AutoModelForCausalLM.from_pretrained(
            args.model,
            local_files_only=True,
            dtype=load_dtype,
            device_map="auto",
            max_memory={0: "4.5GiB", 1: "5.5GiB"} if torch.cuda.device_count() >= 2 else None,
        )
    except TypeError:
        base = AutoModelForCausalLM.from_pretrained(
            args.model,
            local_files_only=True,
            torch_dtype=load_dtype,
            device_map="auto",
            max_memory={0: "4.5GiB", 1: "5.5GiB"} if torch.cuda.device_count() >= 2 else None,
        )
    base.config.use_cache = False
    base.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    base.enable_input_require_grads()
    model = PeftModel.from_pretrained(base, args.init_lora, is_trainable=True)
    for n, p in model.named_parameters():
        if p.requires_grad:
            if "vision_tower" in n or "multi_modal_projector" in n:
                p.requires_grad_(False)
            else:
                p.data = p.data.float()

    trainable = [p for p in model.parameters() if p.requires_grad]
    first_dev = next(model.parameters()).device

    encoded_turns = [
        (encode_turn(tok, t["messages"], t["completion"], args.max_len, model_id=args.model), t["advantage"])
        for t in train_turns
    ]

    # Pre-compute frozen SFT reference token log-probs and behavior old_lps
    ref_lps: list[torch.Tensor] = []
    old_lps: list[torch.Tensor] = []
    if args.ref_lora and args.ref_lora != args.init_lora:
        ref_model = PeftModel.from_pretrained(base, args.ref_lora, is_trainable=False)
        ref_model.eval()
        with torch.no_grad():
            for (ids, lbls), _ in encoded_turns:
                ref_lps.append(completion_token_logprobs(ref_model, ids, lbls, first_dev, amp_dtype=load_dtype).detach())
        del ref_model
    model.eval()
    with torch.no_grad():
        for (ids, lbls), _ in encoded_turns:
            lp = completion_token_logprobs(model, ids, lbls, first_dev, amp_dtype=load_dtype).detach()
            old_lps.append(lp)
            if len(ref_lps) < len(old_lps):
                ref_lps.append(lp)
    print(f"[GRPO iter={args.iteration}] Reference token log-probs computed for {len(ref_lps)} turns in {time.monotonic()-t0:.1f}s", flush=True)

    # Token-level DAPO clipped GRPO + Schulman k3 KL update
    model.train()
    opt = torch.optim.AdamW(trainable, lr=args.lr, weight_decay=0.01)
    scaler = torch.amp.GradScaler("cuda", enabled=(not use_bf16))
    losses: list[float] = []
    kls: list[float] = []
    gstep = 0
    opt.zero_grad(set_to_none=True)
    mean_toks = max(1.0, sum(max(1, int(lp.numel())) for lp in old_lps) / max(1, len(old_lps)))

    for i, (((ids, lbls), adv), (old_lp, ref_lp)) in enumerate(zip(encoded_turns, zip(old_lps, ref_lps)), start=1):
        cur_lp = completion_token_logprobs(model, ids, lbls, first_dev, amp_dtype=load_dtype)
        n_tok = max(1, int(cur_lp.numel()))
        log_ratio = (cur_lp - old_lp).clamp(-3.0, 3.0)
        ratio = torch.exp(log_ratio)
        adv_t = torch.tensor(adv, dtype=torch.float32, device=cur_lp.device)
        surr1 = ratio * adv_t
        surr2 = ratio.clamp(1.0 - args.clip_eps, 1.0 + args.clip_high) * adv_t
        pg_sum = -torch.minimum(surr1, surr2).sum()
        log_r_ref = (ref_lp - cur_lp).clamp(-4.0, 4.0)
        k3_sum = (torch.exp(log_r_ref) - log_r_ref - 1.0).sum()
        loss = (pg_sum + args.kl_beta * k3_sum) / mean_toks
        if not torch.isfinite(loss):
            opt.zero_grad(set_to_none=True)
            continue
        losses.append(float((pg_sum + args.kl_beta * k3_sum).item()) / n_tok)
        kls.append(float((torch.exp(log_r_ref) - log_r_ref - 1.0).mean().item()))
        if use_bf16:
            (loss / args.grad_accum).backward()
        else:
            scaler.scale(loss / args.grad_accum).backward()
        if i % args.grad_accum == 0 or i == len(encoded_turns):
            if not use_bf16:
                scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(trainable, 1.0)
            if use_bf16:
                opt.step()
            else:
                scaler.step(opt)
                scaler.update()
            opt.zero_grad(set_to_none=True)
            gstep += 1
            if gstep % 5 == 0 or gstep == 1:
                print(
                    f"[GRPO iter={args.iteration}] step={gstep} loss={sum(losses[-8:])/max(1,len(losses[-8:])):.4f} "
                    f"mean_abs_kl={sum(kls[-8:])/max(1,len(kls[-8:])):.4f} elapsed={time.monotonic()-t0:.1f}s",
                    flush=True,
                )

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(out_dir))
    tok.save_pretrained(str(out_dir))

    log_path = Path(args.log_path)
    hist = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else {"iterations": []}
    hist["iterations"].append(
        {
            "iteration": args.iteration,
            "init_lora": args.init_lora,
            "output_dir": str(out_dir),
            "rollout_stats": rollout_stats,
            "turns_trained": len(encoded_turns),
            "mean_grpo_loss": round(sum(losses) / max(1, len(losses)), 5),
            "mean_abs_kl": round(sum(kls) / max(1, len(kls)), 5),
            "wall_clock_s": round(time.monotonic() - t0, 1),
        }
    )
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(hist, indent=2))
    print(f"[GRPO iter={args.iteration}] Saved updated adapter to {out_dir} in {time.monotonic()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
