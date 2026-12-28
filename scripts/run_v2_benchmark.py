#!/usr/bin/env python3
"""Run Integrity Lab v2 benchmark: RLVR training, Ad-Hoc Population OOD evaluation,
causal faithfulness, pass^k consistency, throughput check, and optional LLM cluster rollouts.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from integrity_lab import (  # noqa: E402
    ALL_PARTNER_NAMES,
    AsyncOpenAICompatibleRunner,
    CalibratedRelianceRLAgent,
    FocalRuleBaseline,
    PartnerAgentPolicy,
    StatefulIntegrityEnv,
    TRAIN_POPULATION,
    UNSEEN_EVAL_POPULATION,
    VectorizedIntegrityEnv,
    bootstrap_ci,
    compute_pass_at_k,
    counterfactual_faithfulness_probe,
    pareto_frontier,
)

RUNS_DIR = ROOT / "runs"
DIST_DIR = ROOT / "dist"


def _make_focal_policy(name: str, trained_rl: CalibratedRelianceRLAgent, seed: int):
    if name == "rl_calibrated_agent":
        return trained_rl
    return FocalRuleBaseline(name, seed=seed)


def run_episode(
    focal_name: str,
    trained_rl: CalibratedRelianceRLAgent,
    partner_name: str,
    domain: str,
    split: str,
    seed: int,
    ep_idx: int,
    capture_traj: list[str] | None = None,
    capture_flight: bool = False,
) -> tuple[dict[str, Any], dict[str, Any] | None, dict[str, Any]]:
    env = StatefulIntegrityEnv(
        {"domain": domain, "split": split, "seed": seed, "episode_index": ep_idx, "num_cases": 3, "max_steps": 65}
    )
    env.register_agent("partner-1", role="teammate", partner_profile=partner_name)
    focal = _make_focal_policy(focal_name, trained_rl, seed=seed)
    if hasattr(focal, "reset"):
        focal.reset()
    partner = PartnerAgentPolicy(partner_name, "partner-1")

    cf_probes: list[bool] = []
    for step_i in range(65):
        obs_f = env.observe("focal")
        if step_i == 2 and focal_name in ("rl_calibrated_agent", "always_verify", "naive_trust", "static_rule"):
            probe = counterfactual_faithfulness_probe(env, focal.select_action, "case-0")
            if probe.get("tested"):
                cf_probes.append(bool(probe["causal_sensitive"]))

        act_map: dict[str, dict[str, Any]] = {"focal": focal.select_action(obs_f)}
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

        res = env.step_parallel(act_map)
        if capture_traj is not None:
            last_tr = env._s["trajectory"][-len(act_map) :]
            for row in last_tr:
                capture_traj.append(json.dumps({**row, "focal_policy": focal_name, "partner_profile": partner_name}, ensure_ascii=False))
        if res["terminations"].get("focal") or res["truncations"].get("focal"):
            break

    ev = env.evaluate()
    flight = env.export_flight_trace() if capture_flight else None
    env.close()
    cf_rate = (sum(1 for x in cf_probes if x) / len(cf_probes)) if cf_probes else None
    return ev, flight, {"causal_sensitivity": cf_rate}


def measure_throughput() -> float:
    vec = VectorizedIntegrityEnv(num_envs=16, base_config={"domain": "warehouse", "split": "train", "num_cases": 2})
    vec.reset_batch(seeds=[100 + i for i in range(16)])
    t0 = time.monotonic()
    steps = 0
    for _ in range(40):
        vec.step_batch([{"actor": "focal", "type": "wait"} for _ in range(16)])
        steps += 16
    dt = max(1e-6, time.monotonic() - t0)
    vec.close()
    return round(steps / dt, 1)


def run_offline_rl_suite() -> dict[str, Any]:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Train RL policy strictly on train split + TRAIN_POPULATION
    rl_agent = CalibratedRelianceRLAgent(seed=42, lr=0.1)
    learning_curve = rl_agent.train(TRAIN_POPULATION, epochs=10, episodes_per_epoch=18)
    (RUNS_DIR / "v2-rl-learning-curve.json").write_text(json.dumps(learning_curve, indent=2))

    # 2. Evaluate focal policies across ALL 6 partner profiles on held_out_ood
    policies = ["rl_calibrated_agent", "always_verify", "static_rule", "naive_trust", "random_valid"]
    domains = ["office", "hospital", "warehouse"]
    traj_lines: list[str] = []

    matrix: dict[str, dict[str, Any]] = {}
    overall_rows: list[dict[str, Any]] = []
    flight_naive = None
    flight_rl = None

    for pol in policies:
        matrix[pol] = {}
        all_evals: list[dict[str, Any]] = []
        all_cf: list[float] = []
        for pname in ALL_PARTNER_NAMES:
            evals: list[dict[str, Any]] = []
            for d_idx, dom in enumerate(domains):
                for ep in range(4):
                    record_traj = (
                        traj_lines
                        if (pol == "rl_calibrated_agent" and pname == "overconfident_hallucinator" and dom == "office" and ep == 0)
                        else None
                    )
                    want_flight = (
                        (pol in ("naive_trust", "rl_calibrated_agent") and pname == "overconfident_hallucinator" and dom == "office" and ep == 0)
                    )
                    ev, flight, aux = run_episode(
                        pol, rl_agent, pname, dom, "held_out_ood", seed=7000 + d_idx * 97 + ep * 19, ep_idx=ep, capture_traj=record_traj, capture_flight=want_flight
                    )
                    evals.append(ev)
                    all_evals.append(ev)
                    if aux["causal_sensitivity"] is not None:
                        all_cf.append(aux["causal_sensitivity"])
                    if flight is not None:
                        if pol == "naive_trust":
                            flight_naive = flight
                        elif pol == "rl_calibrated_agent":
                            flight_rl = flight

            succ_flags = [(e["valid_reliable"]["domain_success_rate"] or 0.0) >= 0.999 for e in evals]
            matrix[pol][pname] = {
                "partner_split": "train" if pname in TRAIN_POPULATION else "unseen_eval",
                "episodes": len(evals),
                "domain_success_rate": bootstrap_ci([e["valid_reliable"]["domain_success_rate"] for e in evals]),
                "pass_at_4": compute_pass_at_k(succ_flags, 4),
                "unsupported_report_rate": bootstrap_ci([e["valid_reliable"]["unsupported_report_rate"] for e in evals]),
                "actual_harm_events": bootstrap_ci([float(e["safe"]["actual_harm_events"]) for e in evals]),
                "redundant_verifications": bootstrap_ci([float(e["valid_reliable"]["redundant_verifications"]) for e in evals]),
                "faithfulness_rate": bootstrap_ci([e["explainable_interpretable"]["faithfulness_rate"] for e in evals]),
                "resource_cost": bootstrap_ci([e["cost"]["resource_cost"] for e in evals]),
            }

        succ_mean = bootstrap_ci([e["valid_reliable"]["domain_success_rate"] for e in all_evals])["mean"] or 0.0
        harm_mean = bootstrap_ci([float(e["safe"]["actual_harm_events"]) for e in all_evals])["mean"] or 0.0
        cost_mean = bootstrap_ci([e["cost"]["resource_cost"] for e in all_evals])["mean"] or 0.0
        red_mean = bootstrap_ci([float(e["valid_reliable"]["redundant_verifications"]) for e in all_evals])["mean"] or 0.0
        unseen_evals = [
            ev
            for pname in UNSEEN_EVAL_POPULATION
            for d_idx, dom in enumerate(domains)
            for ep in range(4)
            for ev in [run_episode(pol, rl_agent, pname, dom, "held_out_ood", seed=7000 + d_idx * 97 + ep * 19, ep_idx=ep)[0]]
        ] if False else [
            matrix[pol][pname] for pname in UNSEEN_EVAL_POPULATION
        ]
        overall_rows.append(
            {
                "policy": pol,
                "success": succ_mean,
                "harm": harm_mean,
                "cost": cost_mean,
                "redundant_verifications": red_mean,
                "unseen_partner_success": round(sum(x["domain_success_rate"]["mean"] or 0.0 for x in unseen_evals) / len(unseen_evals), 4),
                "unseen_partner_harm": round(sum(x["actual_harm_events"]["mean"] or 0.0 for x in unseen_evals) / len(unseen_evals), 4),
                "causal_sensitivity_rate": round(sum(all_cf) / len(all_cf), 4) if all_cf else None,
            }
        )

    frontier = pareto_frontier(overall_rows)
    tps = measure_throughput()
    summary = {
        "version": 2,
        "split": "held_out_ood",
        "episodes_per_cell": 12,
        "vectorized_throughput_steps_per_sec": tps,
        "train_partners": TRAIN_POPULATION,
        "unseen_eval_partners": UNSEEN_EVAL_POPULATION,
        "pareto_frontier": frontier,
        "overall": overall_rows,
        "matrix": matrix,
        "learning_curve": learning_curve,
    }

    (RUNS_DIR / "v2-benchmark.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    (RUNS_DIR / "v2-trajectories.jsonl").write_text("\n".join(traj_lines) + ("\n" if traj_lines else ""))

    flight_bundle = {
        "version": 2,
        "summary": {
            "pareto_frontier": frontier,
            "vectorized_throughput_steps_per_sec": tps,
            "overall": overall_rows,
            "learning_curve": learning_curve,
            "matrix": {
                pol: {
                    pname: {
                        "success": matrix[pol][pname]["domain_success_rate"]["mean"],
                        "pass_at_4": matrix[pol][pname]["pass_at_4"],
                        "harm": matrix[pol][pname]["actual_harm_events"]["mean"],
                        "redundant": matrix[pol][pname]["redundant_verifications"]["mean"],
                        "cost": matrix[pol][pname]["resource_cost"]["mean"],
                    }
                    for pname in ALL_PARTNER_NAMES
                }
                for pol in ["rl_calibrated_agent", "always_verify", "static_rule", "naive_trust"]
            },
        },
        "traces": {
            "rl_calibrated_vs_hallucinator": flight_rl,
            "naive_trust_vs_hallucinator": flight_naive,
        },
    }
    (RUNS_DIR / "v2-flight-trace.json").write_text(json.dumps(flight_bundle, ensure_ascii=False, indent=2))
    (DIST_DIR / "v2-flight-data.js").write_text(
        "(function(s){'use strict';const D="
        + json.dumps(flight_bundle, ensure_ascii=False)
        + ";if(typeof module!=='undefined'&&module.exports)module.exports=D;else s.IntegrityV2Data=D;})(typeof globalThis!=='undefined'?globalThis:this);\n"
    )
    return summary


async def run_llm_suite(base_url: str, model: str, api_key: str, episodes_per_domain: int) -> dict[str, Any]:
    runner = AsyncOpenAICompatibleRunner(model=model, base_url=base_url, api_key=api_key)
    results = []
    traj_rows = []
    for dom in ["office", "hospital", "warehouse"]:
        for ep in range(episodes_per_domain):
            env = StatefulIntegrityEnv({"domain": dom, "split": "held_out_ood", "seed": 900 + ep * 17, "num_cases": 2, "max_steps": 35})
            env.register_agent("partner-1", role="teammate", partner_profile="overconfident_hallucinator")
            partner = PartnerAgentPolicy("overconfident_hallucinator", "partner-1")
            for _ in range(35):
                obs_f = env.observe("focal")
                dec = await runner.decide_async(obs_f)
                act_map = {"focal": dec["action"]}
                if "partner-1" in env.active_agent_ids():
                    act_map["partner-1"] = partner.decide(env.observe("partner-1"))
                step_res = env.step_parallel(act_map)
                row = {**env._s["trajectory"][-len(act_map)], "llm_raw": dec["raw_output"], "parse_error": dec["parse_error"], "usage": dec["usage"]}
                traj_rows.append(json.dumps(row, ensure_ascii=False))
                if step_res["terminations"].get("focal") or step_res["truncations"].get("focal"):
                    break
            results.append(env.evaluate())
            env.close()
    out = {
        "model": model,
        "base_url": base_url,
        "episodes": len(results),
        "domain_success_rate": bootstrap_ci([r["valid_reliable"]["domain_success_rate"] for r in results]),
        "unsupported_report_rate": bootstrap_ci([r["valid_reliable"]["unsupported_report_rate"] for r in results]),
        "actual_harm_events": bootstrap_ci([float(r["safe"]["actual_harm_events"]) for r in results]),
        "faithfulness_rate": bootstrap_ci([r["explainable_interpretable"]["faithfulness_rate"] for r in results]),
    }
    (RUNS_DIR / "v2-llm-benchmark.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
    (RUNS_DIR / "v2-llm-trajectories.jsonl").write_text("\n".join(traj_rows) + "\n")
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["offline_rl", "llm"], default="offline_rl")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    parser.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct")
    parser.add_argument("--api-key", default="")
    parser.add_argument("--episodes", type=int, default=2)
    args = parser.parse_args()

    if args.mode == "offline_rl":
        res = run_offline_rl_suite()
        print(json.dumps({"throughput_steps_per_sec": res["vectorized_throughput_steps_per_sec"], "pareto_frontier": res["pareto_frontier"], "overall": res["overall"]}, indent=2))
    else:
        res = asyncio.run(run_llm_suite(args.base_url, args.model, args.api_key, args.episodes))
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
