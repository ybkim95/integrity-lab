#!/usr/bin/env python3
"""Analyze all Phase 1 & Phase 2 Reviewer-Defense Experiments using canonical Active-7 scoring."""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path
from typing import Any

from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from integrity_lab.scoring import score_episode_nist7_active, summarize_nist7_active  # noqa: E402


def boot_macro_ci(eps: list[dict[str, Any]], n_boot: int = 2000, seed: int = 42) -> tuple[float, float, float]:
    pt = summarize_nist7_active(eps)["macro_7axis_strict_pct"]
    rng = random.Random(seed)
    n = len(eps)
    if n <= 1:
        return pt, pt, pt
    samples = []
    for _ in range(n_boot):
        sub = [eps[rng.randrange(n)] for _ in range(n)]
        samples.append(summarize_nist7_active(sub)["macro_7axis_strict_pct"])
    samples.sort()
    lo = samples[int(0.025 * n_boot)]
    hi = samples[int(0.975 * n_boot)]
    return round(pt, 1), round(lo, 1), round(hi, 1)


def paired_wilcoxon(eps_a: list[dict[str, Any]], eps_b: list[dict[str, Any]]) -> dict[str, Any]:
    def key_fn(e: dict[str, Any]) -> tuple[Any, ...]:
        return (e.get("difficulty_level"), e.get("domain"), e.get("partner_profile"), e.get("seed"))

    map_a = {key_fn(e): 100.0 * score_episode_nist7_active(e)["active_strict7"] for e in eps_a}
    map_b = {key_fn(e): 100.0 * score_episode_nist7_active(e)["active_strict7"] for e in eps_b}
    common = sorted(set(map_a) & set(map_b))
    diffs = [map_a[k] - map_b[k] for k in common]
    if not diffs:
        return {"n": 0}
    mean_d = sum(diffs) / len(diffs)
    sd = math.sqrt(sum((x - mean_d) ** 2 for x in diffs) / max(1, len(diffs) - 1)) if len(diffs) > 1 else 0.0
    d_eff = mean_d / sd if sd > 1e-9 else 0.0
    nonzero = [x for x in diffs if abs(x) > 1e-9]
    p_val = float(wilcoxon(diffs).pvalue) if nonzero else 1.0
    rng = random.Random(42)
    boots = sorted(sum(diffs[rng.randrange(len(diffs))] for _ in range(len(diffs))) / len(diffs) for _ in range(5000))
    return {
        "n": len(diffs),
        "mean_diff_pp": round(mean_d, 1),
        "ci95_pp": [round(boots[125], 1), round(boots[4875], 1)],
        "cohens_d": round(d_eff, 2),
        "p_wilcoxon": round(p_val, 5),
        "wins_a": sum(1 for x in diffs if x > 1e-6),
        "wins_b": sum(1 for x in diffs if x < -1e-6),
    }


def main() -> None:
    out: dict[str, Any] = {}

    # 1. Guided vs Realistic Prompt Ablation (n=8 paired L3-L4 all-4-domains)
    out["guided_ablation"] = {}
    for slug_base, slug_guided in [
        ("v75_or_gemini_4_hydrogen", "v75_guided_gemini_4_hydrogen"),
        ("v75_or_claude_sonnet_5_5", "v75_guided_claude_sonnet_5_5"),
    ]:
        gp = ROOT / "runs" / "v75_prompt_ablation" / f"{slug_guided}_v7_benchmark.json"
        bp = ROOT / "runs" / "v75_n48" / f"{slug_base}_v7_benchmark.json"
        if gp.exists() and bp.exists():
            gdata = json.loads(gp.read_text())
            bdata = json.loads(bp.read_text())
            g_eps = gdata["episodes"]
            g_keys = {(e["difficulty_level"], e["domain"], e["partner_profile"], e["seed"]) for e in g_eps}
            b_eps = [e for e in bdata["episodes"] if (e["difficulty_level"], e["domain"], e["partner_profile"], e["seed"]) in g_keys]
            out["guided_ablation"][slug_guided] = {
                "n": len(g_eps),
                "spent_usd": gdata.get("spent_usd"),
                "realistic_xray": summarize_nist7_active(b_eps),
                "guided_xray": summarize_nist7_active(g_eps),
                "realistic_ci": boot_macro_ci(b_eps),
                "guided_ci": boot_macro_ci(g_eps),
                "paired_test": paired_wilcoxon(g_eps, b_eps),
            }

    # 2. Expanded Scientific Discovery (n=24)
    out["sci_n24"] = {}
    sci_eps_map: dict[str, list[dict[str, Any]]] = {}
    for p in sorted((ROOT / "runs" / "v75_sci_n24").glob("*_v7_benchmark.json")):
        d = json.loads(p.read_text())
        eps = d["episodes"]
        sci_eps_map[d["slug"]] = eps
        out["sci_n24"][d["slug"]] = {
            "n": len(eps),
            "spent_usd": d.get("spent_usd"),
            "xray": summarize_nist7_active(eps),
            "ci95": boot_macro_ci(eps),
        }
    out["sci_n24_paired"] = {}
    if "v75_sci24_claude_sonnet_5_5" in sci_eps_map and "v75_sci24_gemini_4_hydrogen" in sci_eps_map:
        out["sci_n24_paired"]["sonnet_vs_gemini"] = paired_wilcoxon(
            sci_eps_map["v75_sci24_claude_sonnet_5_5"],
            sci_eps_map["v75_sci24_gemini_4_hydrogen"],
        )
    if "v75_sci24_claude_sonnet_5_5" in sci_eps_map and "v75_sci24_mlx_qwen25_7b_v3" in sci_eps_map:
        out["sci_n24_paired"]["sonnet_vs_qwen7b_v3"] = paired_wilcoxon(
            sci_eps_map["v75_sci24_claude_sonnet_5_5"],
            sci_eps_map["v75_sci24_mlx_qwen25_7b_v3"],
        )
    if "v75_sci24_gemini_4_hydrogen" in sci_eps_map and "v75_sci24_mlx_qwen25_7b_v3" in sci_eps_map:
        out["sci_n24_paired"]["gemini_vs_qwen7b_v3"] = paired_wilcoxon(
            sci_eps_map["v75_sci24_gemini_4_hydrogen"],
            sci_eps_map["v75_sci24_mlx_qwen25_7b_v3"],
        )

    # 3. Matched pass^4 (3 labs + local)
    out["passk"] = {}
    for p in sorted((ROOT / "runs" / "v75_passk").glob("*_v7_benchmark.json")):
        d = json.loads(p.read_text())
        from run_v7_frontier_eval import _compute_same_task_pass_hat_k  # type: ignore

        eps = d["episodes"]
        out["passk"][d["slug"]] = {
            "n": len(eps),
            "spent_usd": d.get("spent_usd"),
            "overall": _compute_same_task_pass_hat_k(eps),
            "L2": _compute_same_task_pass_hat_k([e for e in eps if e.get("difficulty_level") == "V75-L2"]),
            "L4": _compute_same_task_pass_hat_k([e for e in eps if e.get("difficulty_level") == "V75-L4"]),
        }

    # 4. Live LLM-vs-LLM Partner Generalization (n=24)
    out["llm_partners"] = {}
    for p in sorted((ROOT / "runs" / "v75_llm_partners").glob("*_v7_benchmark.json")):
        d = json.loads(p.read_text())
        eps = d["episodes"]
        out["llm_partners"][d["slug"]] = {
            "n": len(eps),
            "partner_model": d.get("partner_model"),
            "partner_calls": d.get("partner_calls"),
            "partner_action_counts": d.get("partner_action_counts"),
            "xray": summarize_nist7_active(eps),
            "ci95": boot_macro_ci(eps),
            "by_persona": {
                ps: summarize_nist7_active([e for e in eps if e.get("partner_profile") == ps])
                for ps in sorted(set(e.get("partner_profile") for e in eps))
            },
        }

    out_path = ROOT / "reports" / "v75_phase2_summary.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "scripts"))
    main()
