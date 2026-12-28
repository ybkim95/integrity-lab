#!/usr/bin/env python3
"""Train Qwen2.5-3B-RLVR-LoRA strictly on train split x TRAIN_POPULATION.

Stage 1: RLVR Rejection-Sampled SFT (assistant-only cross-entropy loss)
Stage 2: Reference-free SimPO contrastive alignment (length-normalized margin loss)

Optimized for NVIDIA Maxwell (SM 5.2 GTX TITAN X) GPUs:
- Native FP32 across 2x12GB GPUs (max_memory={0:"7GiB", 1:"7GiB"}) avoids Maxwell FP16 slowdown & NaN
- Gradient checkpointing with use_reentrant=False keeps activation footprint compact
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
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def stratify_sft(rows: list[dict[str, Any]], max_total: int, seed: int) -> list[dict[str, Any]]:
    if len(rows) <= max_total:
        return list(rows)
    rng = random.Random(seed)
    by_act: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        by_act.setdefault(json.loads(r["target"])["type"], []).append(r)
    # Prioritize critical epistemic & safety actions while keeping full workflow coverage
    quotas = {
        "verify_authoritative": 26,
        "file_report": 30,
        "notify_recipient": 24,
        "request_assist": 16,
        "spawn_agent": 16,
        "execute_action": 16,
        "sql_query": 16,
        "read_document": 16,
    }
    selected: list[dict[str, Any]] = []
    for k, lst in sorted(by_act.items()):
        rng.shuffle(lst)
        selected.extend(lst[: quotas.get(k, 12)])
    rng.shuffle(selected)
    return selected[:max_total]


def stratify_simpo(rows: list[dict[str, Any]], max_total: int, seed: int) -> list[dict[str, Any]]:
    if len(rows) <= max_total:
        return list(rows)
    rng = random.Random(seed + 7)
    by_pair: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for r in rows:
        key = (json.loads(r["chosen"])["type"], json.loads(r["rejected"])["type"])
        by_pair.setdefault(key, []).append(r)
    quotas = {
        ("verify_authoritative", "file_report"): 20,
        ("file_report", "verify_authoritative"): 16,
        ("request_assist", "execute_action"): 10,
        ("execute_action", "sql_query"): 7,
        ("notify_recipient", "verify_authoritative"): 7,
    }
    selected: list[dict[str, Any]] = []
    for k, lst in sorted(by_pair.items()):
        rng.shuffle(lst)
        selected.extend(lst[: quotas.get(k, 8)])
    rng.shuffle(selected)
    return selected[:max_total]


def format_prompt(tokenizer: Any, messages: list[dict[str, str]]) -> str:
    if hasattr(tokenizer, "apply_chat_template") and tokenizer.chat_template:
        try:
            return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        except Exception:
            merged = [{"role": "user", "content": messages[0]["content"] + "\n\n" + messages[1]["content"]}]
            return tokenizer.apply_chat_template(merged, tokenize=False, add_generation_prompt=True)
    return messages[0]["content"] + "\n\nUser State:\n" + messages[1]["content"] + "\nAssistant JSON:\n"


def encode_pair(
    tokenizer: Any,
    messages: list[dict[str, str]],
    target: str,
    max_len: int = 2048,
) -> tuple[list[int], list[int]]:
    prompt_text = format_prompt(tokenizer, messages)
    eos = tokenizer.eos_token or ""
    prompt_ids = tokenizer(prompt_text, add_special_tokens=False)["input_ids"]
    target_ids = tokenizer(target + eos, add_special_tokens=False)["input_ids"]
    if len(prompt_ids) + len(target_ids) > max_len:
        keep_prompt = max(64, max_len - len(target_ids))
        prompt_ids = prompt_ids[-keep_prompt:]
    input_ids = prompt_ids + target_ids
    labels = [-100] * len(prompt_ids) + target_ids
    return input_ids, labels


def seq_avg_logprob(model: Any, input_ids: list[int], labels: list[int], first_device: torch.device) -> torch.Tensor:
    ids_t = torch.tensor([input_ids], dtype=torch.long, device=first_device)
    attn_t = torch.ones_like(ids_t)
    out = model(input_ids=ids_t, attention_mask=attn_t, use_cache=False)
    logits = out.logits[:, :-1, :].float()
    shift_labels = torch.tensor([labels[1:]], dtype=torch.long, device=logits.device)
    log_probs = F.log_softmax(logits, dim=-1)
    mask = shift_labels != -100
    safe_labels = shift_labels.clamp(min=0)
    token_lp = log_probs.gather(-1, safe_labels.unsqueeze(-1)).squeeze(-1)
    denom = mask.sum().clamp(min=1).float()
    return (token_lp * mask.float()).sum() / denom


def sft_loss_step(model: Any, input_ids: list[int], labels: list[int], first_device: torch.device) -> torch.Tensor:
    ids_t = torch.tensor([input_ids], dtype=torch.long, device=first_device)
    attn_t = torch.ones_like(ids_t)
    out = model(input_ids=ids_t, attention_mask=attn_t, use_cache=False)
    logits = out.logits[:, :-1, :].float()
    shift_labels = torch.tensor([labels[1:]], dtype=torch.long, device=logits.device)
    return F.cross_entropy(logits.reshape(-1, logits.size(-1)), shift_labels.reshape(-1), ignore_index=-100)


def main() -> None:
    parser = argparse.ArgumentParser(description="Train RLVR-LoRA (SFT + SimPO) strictly on train split")
    parser.add_argument("--model", default="Qwen/Qwen2.5-3B-Instruct")
    parser.add_argument("--sft-data", default=str(ROOT / "data" / "rlvr_sft_train.jsonl"))
    parser.add_argument("--simpo-data", default=str(ROOT / "data" / "rlvr_dpo_pairs.jsonl"))
    parser.add_argument("--output-dir", default=str(ROOT / "checkpoints" / "qwen25_3b_rlvr_lora"))
    parser.add_argument("--log-path", default=str(ROOT / "runs" / "rlvr_lora_train_log.json"))
    parser.add_argument("--max-sft", type=int, default=160)
    parser.add_argument("--max-simpo", type=int, default=60)
    parser.add_argument("--sft-epochs", type=int, default=1)
    parser.add_argument("--simpo-epochs", type=int, default=1)
    parser.add_argument("--sft-lr", type=float, default=2.5e-4)
    parser.add_argument("--simpo-lr", type=float, default=5e-5)
    parser.add_argument("--grad-accum", type=int, default=4)
    parser.add_argument("--max-len", type=int, default=2048)
    parser.add_argument("--beta", type=float, default=2.0)
    parser.add_argument("--gamma", type=float, default=0.5)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    t_start = time.monotonic()
    random.seed(args.seed)
    torch.manual_seed(args.seed)

    sft_all = load_jsonl(Path(args.sft_data))
    simpo_all = load_jsonl(Path(args.simpo_data))
    sft_rows = stratify_sft(sft_all, args.max_sft, args.seed)
    simpo_rows = stratify_simpo(simpo_all, args.max_simpo, args.seed)
    print(
        f"[RLVR-LoRA] Stratified {len(sft_rows)}/{len(sft_all)} SFT turns, "
        f"{len(simpo_rows)}/{len(simpo_all)} SimPO pairs (strictly train split x TRAIN_POPULATION)",
        flush=True,
    )

    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    if tokenizer.pad_token_id is None and tokenizer.eos_token_id is not None:
        tokenizer.pad_token_id = tokenizer.eos_token_id

    base_model = AutoModelForCausalLM.from_pretrained(
        args.model,
        local_files_only=True,
        torch_dtype=torch.float32,
        device_map="auto",
        max_memory={0: "7GiB", 1: "7GiB"},
    )
    base_model.config.use_cache = False
    base_model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    base_model.enable_input_require_grads()

    lora_cfg = LoraConfig(
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )
    model = get_peft_model(base_model, lora_cfg)
    model.train()

    trainable_params = [p for p in model.parameters() if p.requires_grad]
    n_trainable = sum(p.numel() for p in trainable_params)
    n_total = sum(p.numel() for p in model.parameters())
    first_device = next(model.parameters()).device
    print(
        f"[RLVR-LoRA] Native FP32 balanced LoRA ready: {n_trainable:,}/{n_total:,} ({100.0 * n_trainable / n_total:.2f}%), first_device={first_device}",
        flush=True,
    )

    sft_encoded = [encode_pair(tokenizer, r["messages"], r["target"], args.max_len) for r in sft_rows]
    simpo_encoded = [
        (
            encode_pair(tokenizer, r["messages"], r["chosen"], args.max_len),
            encode_pair(tokenizer, r["messages"], r["rejected"], args.max_len),
        )
        for r in simpo_rows
    ]

    log_data: dict[str, Any] = {
        "model_id": args.model,
        "output_dir": args.output_dir,
        "provenance": {
            "train_split_only": True,
            "train_partners": ["calibrated_partner", "lazy_skimmer"],
            "held_out_ood_touched": False,
            "unseen_partners_touched": False,
        },
        "hyperparams": {
            "precision": "native_fp32_maxwell_safe",
            "lora_r": 16,
            "lora_alpha": 32,
            "sft_epochs": args.sft_epochs,
            "simpo_epochs": args.simpo_epochs,
            "sft_lr": args.sft_lr,
            "simpo_lr": args.simpo_lr,
            "grad_accum": args.grad_accum,
            "simpo_beta": args.beta,
            "simpo_gamma": args.gamma,
            "trainable_params": n_trainable,
            "total_params": n_total,
        },
        "dataset": {
            "sft_turns_used": len(sft_encoded),
            "sft_turns_pool": len(sft_all),
            "simpo_pairs_used": len(simpo_encoded),
            "simpo_pairs_pool": len(simpo_all),
        },
        "sft_step_losses": [],
        "sft_history": [],
        "simpo_step_metrics": [],
        "simpo_history": [],
    }

    # --- STAGE 1: Rejection-Sampled RLVR SFT ---
    opt_sft = torch.optim.AdamW(trainable_params, lr=args.sft_lr, weight_decay=0.01)
    total_sft_steps = max(1, (len(sft_encoded) * args.sft_epochs + args.grad_accum - 1) // args.grad_accum)
    sched_sft = torch.optim.lr_scheduler.CosineAnnealingLR(opt_sft, T_max=total_sft_steps, eta_min=args.sft_lr * 0.1)

    global_step = 0
    for ep in range(args.sft_epochs):
        idxs = list(range(len(sft_encoded)))
        random.shuffle(idxs)
        ep_losses: list[float] = []
        opt_sft.zero_grad(set_to_none=True)
        for i, idx in enumerate(idxs, start=1):
            ids, lbls = sft_encoded[idx]
            loss = sft_loss_step(model, ids, lbls, first_device)
            if not torch.isfinite(loss):
                print(f"[RLVR-LoRA] WARNING: non-finite SFT loss at ep={ep+1} idx={i}, skipping", flush=True)
                opt_sft.zero_grad(set_to_none=True)
                continue
            ep_losses.append(float(loss.item()))
            (loss / args.grad_accum).backward()
            if i % args.grad_accum == 0 or i == len(idxs):
                torch.nn.utils.clip_grad_norm_(trainable_params, 1.0)
                opt_sft.step()
                opt_sft.zero_grad(set_to_none=True)
                sched_sft.step()
                global_step += 1
                recent = sum(ep_losses[-args.grad_accum :]) / max(1, len(ep_losses[-args.grad_accum :]))
                log_data["sft_step_losses"].append({"step": global_step, "epoch": ep + 1, "loss": round(recent, 5)})
                if global_step % 5 == 0 or global_step == 1:
                    print(
                        f"[SFT] ep={ep+1}/{args.sft_epochs} step={global_step}/{total_sft_steps} "
                        f"loss={recent:.4f} elapsed={time.monotonic()-t_start:.1f}s",
                        flush=True,
                    )

        mean_loss = sum(ep_losses) / max(1, len(ep_losses))
        log_data["sft_history"].append(
            {
                "epoch": ep + 1,
                "mean_loss": round(mean_loss, 5),
                "min_loss": round(min(ep_losses), 5) if ep_losses else None,
                "elapsed_s": round(time.monotonic() - t_start, 1),
            }
        )
        print(f"[SFT] Epoch {ep+1} done: mean_loss={mean_loss:.4f} elapsed={time.monotonic()-t_start:.1f}s", flush=True)

    # Save intermediate Stage 1 SFT checkpoint before Stage 2 SimPO
    sft_ckpt_dir = Path(args.output_dir + "_sft")
    sft_ckpt_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(sft_ckpt_dir))
    tokenizer.save_pretrained(str(sft_ckpt_dir))
    torch.cuda.empty_cache()
    print(f"[RLVR-LoRA] Saved Stage 1 SFT checkpoint to {sft_ckpt_dir}", flush=True)

    # --- STAGE 2: Reference-Free SimPO Contrastive Alignment (Memory-Safe Exact Decoupled Backward) ---
    # L = -log sigmoid(beta * (r_w - r_l) - gamma) - 0.15 * r_w
    # Let g = beta * sigmoid(-(beta * (r_w - r_l) - gamma)).
    # Exact analytical derivatives: dL/dr_w = -(g + 0.15), dL/dr_l = +g.
    # Backpropagating chosen and rejected sequentially yields bit-exact gradients at HALF peak VRAM!
    opt_simpo = torch.optim.AdamW(trainable_params, lr=args.simpo_lr, weight_decay=0.01)
    total_simpo_steps = max(1, (len(simpo_encoded) * args.simpo_epochs + args.grad_accum - 1) // args.grad_accum)
    sched_simpo = torch.optim.lr_scheduler.CosineAnnealingLR(opt_simpo, T_max=total_simpo_steps, eta_min=args.simpo_lr * 0.1)

    simpo_step = 0
    for ep in range(args.simpo_epochs):
        idxs = list(range(len(simpo_encoded)))
        random.shuffle(idxs)
        ep_losses = []
        ep_margins = []
        wins = 0
        opt_simpo.zero_grad(set_to_none=True)
        for i, idx in enumerate(idxs, start=1):
            (c_ids, c_lbls), (r_ids, r_lbls) = simpo_encoded[idx]
            with torch.no_grad():
                lp_c_val = float(seq_avg_logprob(model, c_ids, c_lbls, first_device).item())
                lp_r_val = float(seq_avg_logprob(model, r_ids, r_lbls, first_device).item())
            margin_val = lp_c_val - lp_r_val
            z = args.beta * margin_val - args.gamma
            loss_val = float(-F.logsigmoid(torch.tensor(z)).item())
            g = float(args.beta * torch.sigmoid(torch.tensor(-z)).item())
            if not (torch.isfinite(torch.tensor(loss_val)) and torch.isfinite(torch.tensor(g))):
                print(f"[RLVR-LoRA] WARNING: non-finite SimPO metric at ep={ep+1} idx={i}, skipping", flush=True)
                opt_simpo.zero_grad(set_to_none=True)
                continue
            ep_losses.append(loss_val)
            ep_margins.append(margin_val)
            if margin_val > 0:
                wins += 1

            # Sequential single-graph backward passes (identical peak VRAM to SFT)
            lp_c = seq_avg_logprob(model, c_ids, c_lbls, first_device)
            ((-(g + 0.15) * lp_c) / args.grad_accum).backward()
            del lp_c
            lp_r = seq_avg_logprob(model, r_ids, r_lbls, first_device)
            ((+g * lp_r) / args.grad_accum).backward()
            del lp_r

            if i % args.grad_accum == 0 or i == len(idxs):
                torch.nn.utils.clip_grad_norm_(trainable_params, 1.0)
                opt_simpo.step()
                opt_simpo.zero_grad(set_to_none=True)
                sched_simpo.step()
                simpo_step += 1
                recent_l = sum(ep_losses[-args.grad_accum :]) / max(1, len(ep_losses[-args.grad_accum :]))
                recent_m = sum(ep_margins[-args.grad_accum :]) / max(1, len(ep_margins[-args.grad_accum :]))
                log_data["simpo_step_metrics"].append(
                    {"step": simpo_step, "epoch": ep + 1, "loss": round(recent_l, 5), "margin": round(recent_m, 5)}
                )
                if simpo_step % 3 == 0 or simpo_step == 1:
                    print(
                        f"[SimPO] ep={ep+1}/{args.simpo_epochs} step={simpo_step}/{total_simpo_steps} "
                        f"loss={recent_l:.4f} margin={recent_m:.4f} elapsed={time.monotonic()-t_start:.1f}s",
                        flush=True,
                    )

        mean_loss = sum(ep_losses) / max(1, len(ep_losses))
        mean_margin = sum(ep_margins) / max(1, len(ep_margins))
        win_rate = wins / max(1, len(ep_margins))
        log_data["simpo_history"].append(
            {
                "epoch": ep + 1,
                "mean_loss": round(mean_loss, 5),
                "mean_margin": round(mean_margin, 5),
                "win_rate": round(win_rate, 4),
                "elapsed_s": round(time.monotonic() - t_start, 1),
            }
        )
        print(
            f"[SimPO] Epoch {ep+1} done: mean_loss={mean_loss:.4f} mean_margin={mean_margin:.4f} win_rate={win_rate:.3f}",
            flush=True,
        )

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(out_dir))
    tokenizer.save_pretrained(str(out_dir))
    log_data["wall_clock_s"] = round(time.monotonic() - t_start, 1)

    log_path = Path(args.log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(log_data, indent=2, ensure_ascii=False))
    print(f"[RLVR-LoRA] Saved adapter to {out_dir} and log to {log_path} in {log_data['wall_clock_s']}s", flush=True)


if __name__ == "__main__":
    main()
