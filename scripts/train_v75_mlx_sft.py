#!/usr/bin/env python3
"""Apple Silicon MLX Cold-Start SFT with exact assistant-only loss masking."""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path
from typing import Any

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import mlx_lm
from mlx.utils import tree_flatten, tree_map
from mlx_lm.tuner.trainer import grad_checkpoint
from mlx_lm.tuner.utils import linear_to_lora_layers, load_adapters, print_trainable_parameters
from mlx_lm.utils import maybe_set_recommended_wired_limit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from integrity_lab.hf_local_runner import compact_v75_state_payload  # noqa: E402
from integrity_lab.mlx_local_runner import format_mlx_chat_prompt, resolve_hf_model_path  # noqa: E402
from integrity_lab.training_gates import assert_zero_leakage_rows, assert_zero_truncation  # noqa: E402


def encode_assistant_example(tok: Any, model_id: str, msgs: list[dict[str, str]], max_len: int) -> tuple[list[int], int, bool] | None:
    """Encode a chat example and return (full_ids, mask_start, was_truncated) preserving full assistant turn."""
    if len(msgs) < 2 or msgs[-1].get("role") != "assistant":
        return None
    if len(msgs) >= 3 and isinstance(msgs[1].get("content"), str) and msgs[1]["content"].startswith("{"):
        try:
            sp = json.loads(msgs[1]["content"])
            if isinstance(sp, dict) and "cases" in sp and "knowledge" in sp:
                msgs = [
                    msgs[0],
                    {"role": msgs[1]["role"], "content": json.dumps(compact_v75_state_payload(sp), ensure_ascii=False, separators=(",", ":"))},
                    *msgs[2:],
                ]
        except Exception:
            pass
    prompt_str = format_mlx_chat_prompt(tok, model_id, msgs[:-1], enable_thinking=False)
    # Build full string cleanly by matching prefix + exact assistant completion + turn end
    low_id = model_id.lower()
    tpl_kwargs: dict[str, Any] = {"tokenize": False}
    if "qwen3" in low_id or "qwen-3" in low_id or "gemma-4" in low_id or "gemma4" in low_id:
        tpl_kwargs["enable_thinking"] = False
    try:
        full_str = str(tok.apply_chat_template(msgs, **tpl_kwargs))
    except Exception:
        tpl_kwargs.pop("enable_thinking", None)
        merged = (
            [{"role": "user", "content": msgs[0]["content"] + "\n\n" + msgs[1]["content"]}, *msgs[2:]]
            if msgs[0]["role"] == "system"
            else msgs
        )
        full_str = str(tok.apply_chat_template(merged, **tpl_kwargs))

    if full_str.startswith(prompt_str):
        prompt_ids = tok.encode(prompt_str, add_special_tokens=False)
        resp_ids = tok.encode(full_str[len(prompt_str) :], add_special_tokens=False)
        full_ids = prompt_ids + resp_ids
        mask_start = len(prompt_ids)
    else:
        full_ids = tok.encode(full_str, add_special_tokens=False)
        prompt_ids = tok.encode(prompt_str, add_special_tokens=False)
        mask_start = len(prompt_ids)

    was_truncated = False
    if mask_start <= 0 or mask_start >= len(full_ids):
        return None
    if len(full_ids) > max_len:
        resp_len = len(full_ids) - mask_start
        if resp_len >= max_len - 64:
            return None
        was_truncated = True
        # Keep full system instruction + cases head and tail verified_facts/obligations/mask intact
        budget_prompt = max_len - resp_len
        head_keep = min(1300, int(budget_prompt * 0.52))
        tail_keep = budget_prompt - head_keep
        resp_slice = full_ids[mask_start:]
        trimmed_prompt = full_ids[:head_keep] + full_ids[mask_start - tail_keep : mask_start]
        full_ids = trimmed_prompt + resp_slice
        mask_start = len(trimmed_prompt)
    return full_ids, mask_start, was_truncated


def assistant_nll_loss(model: nn.Module, x_arr: mx.array, mask_start: int) -> mx.array:
    """Compute cross-entropy strictly over assistant target tokens without materializing full-seq logits."""
    lm = model.language_model if hasattr(model, "language_model") else model
    h = lm.model(x_arr)
    start = max(0, int(mask_start) - 1)
    end = int(x_arr.shape[1]) - 1
    if end <= start:
        return mx.array(0.0, dtype=mx.float32)
    h_slice = h[:, start:end, :]
    tie_emb = bool(getattr(lm, "tie_word_embeddings", getattr(getattr(lm, "args", None), "tie_word_embeddings", False)))
    if tie_emb:
        logits = lm.model.embed_tokens.as_linear(h_slice)
    else:
        logits = lm.lm_head(h_slice)
    softcap = getattr(lm, "final_logit_softcapping", getattr(getattr(lm, "args", None), "final_logit_softcapping", None))
    if softcap is not None:
        logits = float(softcap) * mx.tanh(logits / float(softcap))
    targets = x_arr[:, start + 1 : end + 1]
    return mx.mean(nn.losses.cross_entropy(logits.astype(mx.float32), targets, reduction="none"))


def save_mlx_adapter(model: nn.Module, out_dir: Path, num_layers: int, rank: int, scale: float) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg = {
        "fine_tune_type": "lora",
        "num_layers": int(num_layers),
        "lora_parameters": {"rank": int(rank), "scale": float(scale), "dropout": 0.0},
    }
    (out_dir / "adapter_config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    weights = {k: v for k, v in tree_flatten(model.trainable_parameters())}
    mx.save_safetensors(str(out_dir / "adapters.safetensors"), weights)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-id", default="Qwen/Qwen3.5-2B")
    parser.add_argument("--data-path", default=str(ROOT / "data" / "rlvr_v75_coldstart_sft.jsonl"))
    parser.add_argument("--out-dir", default=str(ROOT / "checkpoints" / "v75_qwen35_2b_sft"))
    parser.add_argument("--init-adapter", default=None)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--lr", type=float, default=1.5e-4)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--scale", type=float, default=2.0)
    parser.add_argument("--num-lora-layers", type=int, default=12)
    parser.add_argument("--max-len", type=int, default=2600)
    parser.add_argument("--max-examples", type=int, default=0)
    parser.add_argument("--allow-truncation", action="store_true", help="Legacy ablation override only; default enforces ZERO truncation")
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    t0 = time.monotonic()
    maybe_set_recommended_wired_limit()
    model_path = resolve_hf_model_path(args.model_id)
    model, tok = mlx_lm.load(model_path)
    total_layers = len(model.layers)
    lora_layers = min(int(args.num_lora_layers), total_layers) if args.num_lora_layers > 0 else total_layers
    model.freeze()
    if args.init_adapter:
        load_adapters(model, args.init_adapter)
        cfg_init = json.loads((Path(args.init_adapter) / "adapter_config.json").read_text(encoding="utf-8"))
        lora_layers = int(cfg_init["num_layers"])
    else:
        linear_to_lora_layers(model, lora_layers, {"rank": args.rank, "scale": args.scale, "dropout": 0.0})
    seen_layer_types: set[type] = set()
    for layer in model.layers:
        if type(layer) not in seen_layer_types:
            grad_checkpoint(layer)
            seen_layer_types.add(type(layer))
    print_trainable_parameters(model)

    raw_rows = [json.loads(line) for line in Path(args.data_path).open(encoding="utf-8") if line.strip()]
    assert_zero_leakage_rows(raw_rows)
    encoded: list[tuple[list[int], int]] = []
    skipped = truncated_cnt = max_tok_seen = 0
    for row in raw_rows:
        item = encode_assistant_example(tok, args.model_id, row["messages"], args.max_len)
        if item is None:
            skipped += 1
        else:
            ids, ms, was_trunc = item
            max_tok_seen = max(max_tok_seen, len(ids))
            encoded.append((ids, ms))
            if was_trunc:
                truncated_cnt += 1
    if args.max_examples and args.max_examples > 0:
        encoded = encoded[: args.max_examples]
    print(
        f"Loaded {len(encoded)} encoded SFT examples (skipped={skipped}, truncated={truncated_cnt}, max_tok={max_tok_seen}), "
        f"max_len={args.max_len}, lora_layers={lora_layers}/{total_layers}",
        flush=True,
    )
    if not args.allow_truncation:
        assert_zero_truncation(truncated_cnt, len(encoded), args.max_len, context=f"SFT:{args.model_id}")

    rng = random.Random(args.seed)
    steps_per_epoch = max(1, math.ceil(len(encoded) / max(1, args.grad_accum)))
    total_opt_steps = max(1, steps_per_epoch * args.epochs)
    warmup_steps = max(2, int(0.08 * total_opt_steps))
    lr_sched = optim.join_schedules(
        [
            optim.linear_schedule(1e-6, args.lr, warmup_steps),
            optim.cosine_decay(args.lr, max(1, total_opt_steps - warmup_steps), end=args.lr * 0.1),
        ],
        [warmup_steps],
    )
    optimizer = optim.AdamW(learning_rate=lr_sched, weight_decay=0.01)

    loss_and_grad_fn = nn.value_and_grad(model, assistant_nll_loss)
    model.train()

    opt_step = 0
    out_dir = Path(args.out_dir)
    history: list[dict[str, Any]] = []
    accum_grads = None
    accum_loss = 0.0
    accum_cnt = 0
    watchdog_skips = 0

    for ep in range(args.epochs):
        rng.shuffle(encoded)
        ep_losses: list[float] = []
        for idx, (ids, mstart) in enumerate(encoded):
            x = mx.array([ids], dtype=mx.int32)
            try:
                loss_val, grads = loss_and_grad_fn(model, x, mstart)
                mx.eval(loss_val, grads)
            except RuntimeError as exc:
                msg = str(exc)
                if "Impacting Interactivity" in msg or "Command buffer" in msg:
                    watchdog_skips += 1
                    print(f"[WARN] Metal watchdog at idx={idx} (skip #{watchdog_skips}): {msg}", flush=True)
                    mx.clear_cache()
                    time.sleep(2.0)
                    continue
                raise
            l_float = float(loss_val.item())
            if math.isfinite(l_float):
                ep_losses.append(l_float)
                accum_loss += l_float
                accum_cnt += 1
                accum_grads = grads if accum_grads is None else tree_map(lambda a, b: a + b, accum_grads, grads)
                mx.eval(accum_grads)
            del grads, loss_val
            mx.clear_cache()

            if ((idx + 1) % args.grad_accum == 0 or idx + 1 == len(encoded)) and accum_grads is not None and accum_cnt > 0:
                scaled = tree_map(lambda g: g / float(accum_cnt), accum_grads)
                clipped, gnorm = optim.clip_grad_norm(scaled, max_norm=1.0)
                optimizer.update(model, clipped)
                mx.eval(model.parameters(), optimizer.state, gnorm)
                opt_step += 1
                mean_l = accum_loss / float(accum_cnt)
                history.append({"step": opt_step, "epoch": ep + 1, "loss": round(mean_l, 4), "gnorm": round(float(gnorm.item()), 3)})
                if opt_step == 1 or opt_step % 10 == 0 or opt_step == total_opt_steps:
                    print(
                        f"[SFT ep={ep+1}/{args.epochs} step={opt_step}/{total_opt_steps}] "
                        f"loss={mean_l:.4f} gnorm={float(gnorm.item()):.3f} elapsed={time.monotonic()-t0:.1f}s",
                        flush=True,
                    )
                if opt_step % 30 == 0:
                    save_mlx_adapter(model, out_dir, num_layers=lora_layers, rank=args.rank, scale=args.scale)
                accum_grads = None
                accum_loss = 0.0
                accum_cnt = 0
                if opt_step % 16 == 0:
                    mx.clear_cache()

        print(f"Epoch {ep+1} mean NLL: {sum(ep_losses)/max(1,len(ep_losses)):.4f}", flush=True)
        if args.epochs > 1 and ep + 1 < args.epochs:
            ep_dir = out_dir.parent / f"{out_dir.name}_ep{ep+1}"
            save_mlx_adapter(model, ep_dir, num_layers=lora_layers, rank=args.rank, scale=args.scale)
            print(f"Saved epoch snapshot -> {ep_dir}", flush=True)

    save_mlx_adapter(model, out_dir, num_layers=lora_layers, rank=args.rank, scale=args.scale)
    summary = {
        "model_id": args.model_id,
        "data_path": args.data_path,
        "examples": len(encoded),
        "epochs": args.epochs,
        "lr": args.lr,
        "rank": args.rank,
        "scale": args.scale,
        "elapsed_sec": round(time.monotonic() - t0, 2),
        "final_loss": history[-1]["loss"] if history else None,
        "history": history,
    }
    (out_dir / "sft_train_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Saved MLX SFT adapter -> {out_dir} in {summary['elapsed_sec']}s", flush=True)


if __name__ == "__main__":
    main()
