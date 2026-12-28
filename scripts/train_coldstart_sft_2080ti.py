#!/usr/bin/env python3
"""Fast Cold-Start <think>+JSON SFT LoRA trainer on Turing SM 7.5 (RTX 2080 Ti FP16 Tensor Cores).

Produces the compact cold-start SFT checkpoint (`checkpoints/qwen25_3b_v3_sft`) that serves BOTH as:
  1. The clean `SFT-only` ablation baseline (proving how much On-Policy GRPO adds over SFT!)
  2. The initial policy & KL reference anchor for Multi-Turn On-Policy GRPO (`train_grpo_rlvr.py`).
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


def encode_sample(tokenizer: Any, messages: list[dict[str, str]], target: str, max_len: int, model_id: str = "") -> tuple[list[int], list[int]]:
    p_txt = format_prompt(tokenizer, messages, model_id=model_id)
    eos = tokenizer.eos_token or ""
    p_ids = tokenizer(p_txt, add_special_tokens=False)["input_ids"]
    t_ids = tokenizer(target + eos, add_special_tokens=False)["input_ids"]
    if len(p_ids) + len(t_ids) > max_len:
        p_ids = p_ids[-(max_len - len(t_ids)) :]
    return p_ids + t_ids, [-100] * len(p_ids) + t_ids


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-3B-Instruct")
    ap.add_argument("--data", default=str(ROOT / "data" / "rlvr_v3_coldstart_sft.jsonl"))
    ap.add_argument("--output-dir", default=str(ROOT / "checkpoints" / "qwen25_3b_v3_sft"))
    ap.add_argument("--log-path", default=str(ROOT / "runs" / "v3_coldstart_sft_log.json"))
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--grad-accum", type=int, default=4)
    ap.add_argument("--max-len", type=int, default=3072)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    t0 = time.monotonic()
    random.seed(args.seed)
    torch.manual_seed(args.seed)

    rows = [json.loads(l) for l in Path(args.data).read_text(encoding="utf-8").splitlines() if l.strip()]
    low_id = args.model.lower()
    use_bf16 = ("gemma-3" in low_id or "gemma3" in low_id or "gemma-4" in low_id) and torch.cuda.is_bf16_supported()
    load_dtype = torch.bfloat16 if use_bf16 else torch.float16
    tok_kwargs: dict[str, Any] = {"local_files_only": True}
    if "mistral" in low_id or "ministral" in low_id:
        tok_kwargs["fix_mistral_regex"] = True
    try:
        tok = AutoTokenizer.from_pretrained(args.model, **tok_kwargs)
    except TypeError:
        tok_kwargs.pop("fix_mistral_regex", None)
        tok = AutoTokenizer.from_pretrained(args.model, **tok_kwargs)
    if tok.pad_token_id is None and tok.eos_token_id is not None:
        tok.pad_token_id = tok.eos_token_id

    # Native FP16 (or BF16 for Gemma-3) base + FP32 LoRA weights -> fast on RTX 2080 Ti!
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

    # Auto-detect attention/MLP linear projection names across Qwen3, Phi-4-mini (fused qkv_proj/gate_up_proj), Gemma-3, Llama
    mod_names = {n.split(".")[-1] for n, _ in base.named_modules()}
    if "qkv_proj" in mod_names and "gate_up_proj" in mod_names:
        target_mods = ["qkv_proj", "o_proj", "gate_up_proj", "down_proj"]
    else:
        target_mods = [m for m in ("q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj") if m in mod_names]
    lora_cfg = LoraConfig(
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=target_mods,
    )
    model = get_peft_model(base, lora_cfg)
    for n, p in model.named_parameters():
        if p.requires_grad:
            if "vision_tower" in n or "multi_modal_projector" in n:
                p.requires_grad_(False)
            else:
                p.data = p.data.float()
    model.train()

    trainable = [p for p in model.parameters() if p.requires_grad]
    first_dev = next(model.parameters()).device
    encoded = [encode_sample(tok, r["messages"], r["target"], args.max_len, model_id=args.model) for r in rows]
    max_seq = max(len(x[0]) for x in encoded)
    print(
        f"[ColdStart-SFT] Loaded {len(encoded)} turns (max_seq={max_seq} <= {args.max_len}), "
        f"model={args.model}, dtype={load_dtype}, targets={target_mods}, trainable_tensors={len(trainable)}, dev={first_dev}",
        flush=True,
    )

    opt = torch.optim.AdamW(trainable, lr=args.lr, weight_decay=0.01)
    total_steps = max(1, (len(encoded) * args.epochs + args.grad_accum - 1) // args.grad_accum)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=total_steps, eta_min=args.lr * 0.1)
    scaler = torch.amp.GradScaler("cuda", enabled=(not use_bf16))

    step_log: list[dict[str, Any]] = []
    ep_log: list[dict[str, Any]] = []
    gstep = 0

    for ep in range(args.epochs):
        idxs = list(range(len(encoded)))
        random.shuffle(idxs)
        ep_losses: list[float] = []
        opt.zero_grad(set_to_none=True)
        for i, idx in enumerate(idxs, start=1):
            ids, lbls = encoded[idx]
            ids_t = torch.tensor([ids], dtype=torch.long, device=first_dev)
            attn_t = torch.ones_like(ids_t)
            n_comp = sum(1 for x in lbls if x != -100)
            keep_k = min(len(ids), n_comp + 1)
            with torch.amp.autocast("cuda", dtype=load_dtype):
                try:
                    out = model(input_ids=ids_t, attention_mask=attn_t, use_cache=False, logits_to_keep=keep_k)
                    used_keep = (out.logits.shape[1] == keep_k)
                except TypeError:
                    out = model(input_ids=ids_t, attention_mask=attn_t, use_cache=False)
                    used_keep = False
            if used_keep:
                target_tail = torch.tensor([lbls[-n_comp:]], dtype=torch.long, device=out.logits.device)
                active_logits = out.logits[:, :-1, :].reshape(-1, out.logits.shape[-1]).float()
                loss = F.cross_entropy(active_logits, target_tail.reshape(-1))
            else:
                shift_lbl = torch.tensor([lbls[1:]], dtype=torch.long, device=out.logits.device)
                mask = shift_lbl != -100
                active_logits = out.logits[:, :-1, :][mask].float()
                loss = F.cross_entropy(active_logits, shift_lbl[mask])
            if not torch.isfinite(loss):
                opt.zero_grad(set_to_none=True)
                continue
            ep_losses.append(float(loss.item()))
            if use_bf16:
                (loss / args.grad_accum).backward()
            else:
                scaler.scale(loss / args.grad_accum).backward()
            if i % args.grad_accum == 0 or i == len(idxs):
                if not use_bf16:
                    scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(trainable, 1.0)
                if use_bf16:
                    opt.step()
                else:
                    scaler.step(opt)
                    scaler.update()
                opt.zero_grad(set_to_none=True)
                sched.step()
                gstep += 1
                rec = sum(ep_losses[-args.grad_accum :]) / max(1, len(ep_losses[-args.grad_accum :]))
                step_log.append({"step": gstep, "epoch": ep + 1, "loss": round(rec, 5)})
                if gstep % 5 == 0 or gstep == 1:
                    print(f"[ColdStart-SFT] ep={ep+1}/{args.epochs} step={gstep}/{total_steps} loss={rec:.4f} elapsed={time.monotonic()-t0:.1f}s", flush=True)
        ep_mean = sum(ep_losses) / max(1, len(ep_losses))
        ep_log.append({"epoch": ep + 1, "mean_loss": round(ep_mean, 5), "elapsed_s": round(time.monotonic() - t0, 1)})
        print(f"[ColdStart-SFT] Epoch {ep+1} done: mean_loss={ep_mean:.4f} elapsed={time.monotonic()-t0:.1f}s", flush=True)

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(out_dir))
    tok.save_pretrained(str(out_dir))
    log_obj = {
        "model": args.model,
        "output_dir": str(out_dir),
        "turns": len(encoded),
        "max_seq_tokens": max_seq,
        "epochs": args.epochs,
        "wall_clock_s": round(time.monotonic() - t0, 1),
        "epoch_history": ep_log,
        "step_losses": step_log,
    }
    Path(args.log_path).write_text(json.dumps(log_obj, indent=2))
    print(f"[ColdStart-SFT] Saved to {out_dir} in {log_obj['wall_clock_s']}s", flush=True)


if __name__ == "__main__":
    main()
