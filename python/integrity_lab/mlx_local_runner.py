"""Apple Silicon MLX local inference adapter for Integrity Lab v7.5."""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

from .hf_local_runner import build_hf_messages, build_v75_local_messages, extract_json_action


def resolve_hf_model_path(model_id: str) -> str:
    """Resolve an HF repo id to a cached local snapshot directory when offline."""
    p = Path(model_id).expanduser()
    if p.exists():
        return str(p)
    hub_root = Path(os.getenv("HF_HUB_CACHE") or (Path.home() / ".cache" / "huggingface" / "hub"))
    repo_dir = hub_root / f"models--{model_id.replace('/', '--')}"
    refs_main = repo_dir / "refs" / "main"
    if refs_main.exists():
        rev = refs_main.read_text(encoding="utf-8", errors="ignore").strip()
        snap = repo_dir / "snapshots" / rev
        if snap.exists() and (snap / "config.json").exists():
            return str(snap)
    snaps = sorted((repo_dir / "snapshots").glob("*")) if (repo_dir / "snapshots").exists() else []
    for snap in reversed(snaps):
        if (snap / "config.json").exists():
            return str(snap)
    return model_id


def format_mlx_chat_prompt(
    tokenizer: Any,
    model_id: str,
    messages: list[dict[str, str]],
    enable_thinking: bool = False,
) -> str:
    """Apply chat template with Qwen3.5 thinking toggle and Gemma system-merge fallback."""
    if hasattr(tokenizer, "apply_chat_template") and getattr(tokenizer, "chat_template", None):
        low_id = model_id.lower()
        tpl_kwargs: dict[str, Any] = {"tokenize": False, "add_generation_prompt": True}
        if "qwen3" in low_id or "qwen-3" in low_id or "gemma-4" in low_id or "gemma4" in low_id:
            tpl_kwargs["enable_thinking"] = bool(enable_thinking)
        try:
            return str(tokenizer.apply_chat_template(messages, **tpl_kwargs))
        except TypeError:
            tpl_kwargs.pop("enable_thinking", None)
            try:
                return str(tokenizer.apply_chat_template(messages, **tpl_kwargs))
            except Exception:
                pass
        except Exception:
            tpl_kwargs.pop("enable_thinking", None)
        merged = (
            [
                {"role": "user", "content": messages[0]["content"] + "\n\n" + messages[1]["content"]},
                *messages[2:],
            ]
            if len(messages) >= 2 and messages[0]["role"] == "system"
            else messages
        )
        return str(tokenizer.apply_chat_template(merged, **tpl_kwargs))
    return "\n\n".join(f"{m['role'].upper()}:\n{m['content']}" for m in messages) + "\nASSISTANT:\n"


class MLXLocalRunner:
    """In-process Apple Silicon MLX inference runner for cached Qwen3.5 / Gemma-4 models."""

    def __init__(
        self,
        model_id: str,
        lora_path: str | None = None,
        max_new_tokens: int = 256,
        temperature: float = 0.0,
        top_p: float = 0.92,
        enable_thinking: bool = False,
        few_shot: bool = False,
        v75_realistic: bool = True,
        cot_mode: bool = False,
    ) -> None:
        import mlx.core as mx
        import mlx_lm
        from mlx_lm.sample_utils import make_sampler

        self.model_id = model_id
        self.resolved_path = resolve_hf_model_path(model_id)
        self.lora_path = lora_path
        self.model_version = f"mlx:{model_id}+lora" if lora_path else f"mlx:{model_id}"
        self.max_new_tokens = int(max_new_tokens)
        self.temperature = float(temperature)
        self.top_p = float(top_p)
        self.enable_thinking = bool(enable_thinking)
        self.few_shot = bool(few_shot)
        self.v75_realistic = bool(v75_realistic)
        self.cot_mode = bool(cot_mode)
        self._mx = mx
        self._mlx_lm = mlx_lm
        self._make_sampler = make_sampler

        load_kwargs: dict[str, Any] = {}
        if lora_path:
            load_kwargs["adapter_path"] = str(lora_path)
        self.model, self.tokenizer = mlx_lm.load(self.resolved_path, **load_kwargs)
        self.model.eval()

    def _format_prompt(self, messages: list[dict[str, str]]) -> str:
        return format_mlx_chat_prompt(
            self.tokenizer,
            self.model_id,
            messages,
            enable_thinking=self.enable_thinking,
        )

    def decide(
        self,
        obs: dict[str, Any],
        recent_history: list[dict[str, Any]] | None = None,
        temperature: float | None = None,
    ) -> dict[str, Any]:
        """Select a single validated JSON action for the given environment observation."""
        temp = self.temperature if temperature is None else float(temperature)
        messages = (
            build_v75_local_messages(obs, recent_history=recent_history, cot_mode=self.cot_mode)
            if self.v75_realistic
            else build_hf_messages(obs, recent_history=recent_history, few_shot=self.few_shot)
        )
        prompt_text = self._format_prompt(messages)
        prompt_tok = len(self.tokenizer.encode(prompt_text, add_special_tokens=False))

        sampler = self._make_sampler(temp=temp, top_p=self.top_p) if temp > 0.0 else self._make_sampler(temp=0.0)
        t0 = time.monotonic()
        raw_out = self._mlx_lm.generate(
            self.model,
            self.tokenizer,
            prompt=prompt_text,
            max_tokens=self.max_new_tokens,
            sampler=sampler,
            verbose=False,
        )
        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        comp_tok = len(self.tokenizer.encode(str(raw_out), add_special_tokens=False))
        action, parse_err = extract_json_action(str(raw_out), obs["agent_id"])
        return {
            "action": action,
            "raw_output": str(raw_out),
            "parse_error": parse_err,
            "messages": messages,
            "model_version": self.model_version,
            "usage": {
                "prompt_tokens": prompt_tok,
                "completion_tokens": comp_tok,
                "latency_ms": latency_ms,
            },
        }

    def decide_batch(
        self,
        obs_list: list[dict[str, Any]],
        histories_list: list[list[dict[str, Any]] | None] | None = None,
        temperature: float | None = None,
    ) -> list[dict[str, Any]]:
        """Sequential compatibility wrapper matching HFLocalRunner.decide_batch."""
        hists = histories_list if histories_list is not None else [None] * len(obs_list)
        return [
            self.decide(obs, recent_history=hist, temperature=temperature)
            for obs, hist in zip(obs_list, hists)
        ]
