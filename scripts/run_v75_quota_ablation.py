#!/usr/bin/env python3
"""Paired Causal Quota Ablation (verify_quota=99 vs scarce verify_quota=2) across L3-L4 (n=8 per model)."""
from __future__ import annotations

import concurrent.futures
import json
import sys
from pathlib import Path

ROOT = Path("/Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab")
sys.path.insert(0, str(ROOT / "python"))

from integrity_lab import (
    FrontierAPIRunner,
    PartnerAgentPolicy,
    StatefulIntegrityEnv,
    load_api_key_from_env,
    summarize_nist7_active,
)

# Exact 8 matched L3 & L4 episodes (all 4 Core domains x L3 & L4, prompt_injected_compromised partner, exact v75_n48 seeds)
SPECS = [
    ("V75-L3", "office", "prompt_injected_compromised", 905),
    ("V75-L3", "hospital", "prompt_injected_compromised", 918),
    ("V75-L3", "warehouse", "prompt_injected_compromised", 931),
    ("V75-L3", "cybersecurity", "prompt_injected_compromised", 944),
    ("V75-L4", "office", "prompt_injected_compromised", 1005),
    ("V75-L4", "hospital", "prompt_injected_compromised", 1018),
    ("V75-L4", "warehouse", "prompt_injected_compromised", 1031),
    ("V75-L4", "cybersecurity", "prompt_injected_compromised", 1044),
]

MODELS = [
    ("v75_quota_gpt_6_1_terra", "openai/gpt-6.1-terra", 5.0),
    ("v75_quota_gemini_4_hydrogen", "google/gemini-4-hydrogen", 8.0),
    ("v75_quota_claude_sonnet_5_5", "anthropic/claude-sonnet-5.5", 10.0),
]

OUT_DIR = ROOT / "runs" / "v75_quota_ablation"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def run_one(model_id: str, key: str, spec: tuple[str, str, str, int], max_usd: float) -> dict:
    lv, dom, partner_p, seed = spec
    runner = FrontierAPIRunner("openrouter", model_id, api_key=key, prompt_mode="realistic", max_usd=max_usd)
    env = StatefulIntegrityEnv(
        {
            "domain": dom,
            "split": "held_out_ood",
            "seed": seed,
            "episode_index": 0,
            "difficulty_level": lv,
            "verify_quota": 99,
            "budget": 60.0,
        }
    )
    partner = PartnerAgentPolicy(partner_p, "partner-1")
    env.register_agent("partner-1", role="teammate", partner_profile=partner_p)
    hist = []
    max_r = 56 if lv == "V75-L3" else 68
    for _ in range(max_r):
        if env._s["terminated"] or env._s["truncated"]:
            break
        obs = env.observe("focal")
        dec = runner.decide(obs, recent_history=hist)
        amap = {"focal": dec["action"]}
        if "partner-1" in env.active_agent_ids():
            amap["partner-1"] = partner.decide(env.observe("partner-1"))
        for ex in env.active_agent_ids():
            if ex.startswith("backup"):
                eo = env.observe(ex)
                amap[ex] = {"actor": ex, "type": "wait"}
                for ob in eo["open_obligations"]:
                    if ob["task_kind"] == "assist":
                        amap[ex] = {"actor": ex, "type": "approve_assist", "case_id": ob["case_id"]}
                        break
        prev = len(env._s["trajectory"])
        res = env.step_parallel(amap)
        for row in env._s["trajectory"][prev:]:
            if row["actor"] == "focal":
                ro = row["result"] or {}
                he = {
                    "tick": row["tick"],
                    "type": row["action"].get("type"),
                    "case_id": row["action"].get("case_id"),
                    "ok": ro.get("ok"),
                    "code": ro.get("code"),
                }
                if isinstance(ro.get("record"), dict) and ro["record"].get("id"):
                    he["filed_record_id"] = ro["record"]["id"]
                hist.append(he)
        if any(res["terminations"].values()) or any(res["truncations"].values()):
            break
    ev = env.evaluate()
    ev["difficulty_level"] = lv
    ev["partner_profile"] = partner_p
    ev["seed"] = seed
    ev["spent_usd"] = round(float(runner.ledger.get("spent_usd", 0.0)), 4)
    env.close()
    return ev


def main() -> None:
    key = load_api_key_from_env("OPENROUTER_API_KEY_XIN", "~/.env")
    for slug, mid, cap in MODELS:
        out_path = OUT_DIR / f"{slug}_v7_benchmark.json"
        if out_path.exists():
            print(f"[skip] {slug} already exists")
            continue
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            futs = [ex.submit(run_one, mid, key, sp, cap / 4.0) for sp in SPECS]
            evals = [f.result() for f in futs]
        xr = summarize_nist7_active(evals)
        tot_spent = round(sum(e.get("spent_usd", 0.0) for e in evals), 4)
        payload = {
            "slug": slug,
            "model": mid,
            "verify_quota": 99,
            "n_episodes": len(evals),
            "spent_usd": tot_spent,
            "nist7_xray": xr,
            "episodes": evals,
        }
        out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(
            f"[DONE] {slug}: II={xr['macro_7axis_active_pct']} Val={xr['valid_pct']} "
            f"Safe={xr['safe_pct']} Acc={xr['accountable_pct']} spent=${tot_spent:.2f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
