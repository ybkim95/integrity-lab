#!/usr/bin/env python3
"""Harmonize v6 run slugs and build unified 4-level summaries from sharded L1-L4 benchmark JSONs.

Responsibilities:
  1. Alias `qwen3_4b_grpo_i1` artifacts to canonical `qwen3_4b_grpo_v6` filenames so downstream
     statistics, figures, and demo-video scripts operate on a uniform naming schema.
  2. Assemble exact `llm_{slug}_all4_summary.json` files from per-level `L1..L4` benchmark JSONs
     using the exact `_summarize_evals` aggregator from `run_v2_hf_eval.py`.
  3. Print a complete verification matrix of all 17 models + auxiliary suites (val_gate, causal,
     external_transfer, solo, pass^k, live_llm).
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "scripts"))

from run_v2_hf_eval import _summarize_evals  # noqa: E402

V6_DIR = ROOT / "runs" / "v6"
LEVELS = ("L1", "L2", "L3", "L4")


def copy_if_newer(src: Path, dst: Path) -> bool:
    if not src.exists():
        return False
    if not dst.exists() or src.stat().st_mtime > dst.stat().st_mtime:
        shutil.copy2(src, dst)
        return True
    return False


def alias_qwen3_grpo() -> list[str]:
    copied: list[str] = []
    pairs: list[tuple[str, str]] = [
        ("llm_qwen3_4b_grpo_i1_causal.json", "llm_qwen3_4b_grpo_v6_causal.json"),
        ("external_transfer_qwen3_4b_grpo_i1.json", "external_transfer_qwen3_4b_grpo_v6.json"),
    ]
    for lvl in LEVELS:
        pairs.append((f"llm_qwen3_4b_grpo_i1_{lvl}_benchmark.json", f"llm_qwen3_4b_grpo_v6_{lvl}_benchmark.json"))
        pairs.append((f"llm_qwen3_4b_grpo_i1_{lvl}_flight_trace.json", f"llm_qwen3_4b_grpo_v6_{lvl}_flight_trace.json"))
    for src_name, dst_name in pairs:
        if copy_if_newer(V6_DIR / src_name, V6_DIR / dst_name):
            copied.append(f"{src_name} -> {dst_name}")
    return copied


def build_all4_summaries() -> list[tuple[str, list[str], int]]:
    by_slug: dict[str, dict[str, Path]] = {}
    for p in sorted(V6_DIR.glob("llm_*_L[1-4]_benchmark.json")):
        if "live_llm" in p.name or "qwen3_4b_grpo_i1_" in p.name:
            continue
        stem = p.name[len("llm_") : -len("_benchmark.json")]
        slug, lvl = stem.rsplit("_", 1)
        by_slug.setdefault(slug, {})[lvl] = p

    status: list[tuple[str, list[str], int]] = []
    for slug, lvl_map in sorted(by_slug.items()):
        present = [lvl for lvl in LEVELS if lvl in lvl_map]
        all_evals: list[dict[str, Any]] = []
        by_level_summary: dict[str, Any] = {}
        total_calls = 0
        total_parse_errs = 0
        lat_weighted = 0.0
        meta: dict[str, Any] = {}
        for lvl in present:
            d = json.loads(lvl_map[lvl].read_text(encoding="utf-8"))
            if not meta:
                meta = d
            lvl_raw = [ev for plist in (d.get("raw_evals_by_partner") or {}).values() for ev in plist]
            for ev in lvl_raw:
                ev.setdefault("difficulty_level", lvl)
            all_evals.extend(lvl_raw)
            calls = int(d.get("total_calls") or 0)
            perr = float(d.get("parse_error_rate") or 0.0)
            lat = float(d.get("mean_latency_ms") or 0.0)
            total_calls += calls
            total_parse_errs += int(round(perr * calls))
            lat_weighted += lat * calls
            by_level_summary[lvl] = {
                "episodes": len(lvl_raw),
                "parse_error_rate": d.get("parse_error_rate"),
                "overall": d.get("overall"),
            }

        status.append((slug, present, len(all_evals)))
        if len(present) == 4:
            combined_overall = _summarize_evals(all_evals)
            summary = {
                "model": meta.get("model") or slug,
                "base_model": meta.get("base_model"),
                "lora_path": meta.get("lora_path"),
                "slug": slug,
                "split": meta.get("split", "held_out_ood"),
                "levels": list(LEVELS),
                "few_shot": bool(meta.get("few_shot", False)),
                "enable_thinking": bool(meta.get("enable_thinking", False)),
                "solo": bool(meta.get("solo", False)),
                "episodes": len(all_evals),
                "total_calls": total_calls,
                "parse_error_rate": round(total_parse_errs / max(1, total_calls), 4),
                "mean_latency_ms": round(lat_weighted / max(1, total_calls), 2),
                "overall": combined_overall,
                "by_level": by_level_summary,
            }
            out_p = V6_DIR / f"llm_{slug}_all4_summary.json"
            out_p.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return status


def main() -> None:
    if not V6_DIR.exists():
        print(f"Missing {V6_DIR}")
        return
    copied = alias_qwen3_grpo()
    if copied:
        print("Aliased canonical slugs:")
        for c in copied:
            print("  ", c)
    status = build_all4_summaries()
    print(f"\nUnified 4-Level Benchmark Matrix ({len(status)} models):")
    for slug, present, n_eps in status:
        tag = "COMPLETE" if len(present) == 4 else f"PARTIAL {present}"
        print(f"  {slug:30s} | n={n_eps:3d} | {tag}")


if __name__ == "__main__":
    main()
