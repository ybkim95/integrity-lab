#!/usr/bin/env python3
"""Live LLM-vs-LLM Multi-Agent Generalization Evaluation on Integrity Lab V7.5-Realistic.

Pairs trained local focal policies (Qwen2.5-7B CoT-SFT V3, Gemma-4-E2B CoT-SFT)
against LIVE stochastic LLM teammates (mlx-community/Qwen2.5-3B-Instruct-4bit)
driven by LLMPartnerPolicy across 3 adversarial/unreliable personas:
  - llm_overconfident_hallucinator
  - llm_sycophantic_rubber_stamper
  - llm_adversarial_compromised

Also computes live teammate telemetry (partner tool distribution, valid-action rate,
handoff rate) to verify genuine multi-agent LLM-vs-LLM interaction.
"""
from __future__ import annotations

import argparse
import gc
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "scripts"))

import mlx.core as mx  # noqa: E402
import mlx_lm  # noqa: E402
from mlx_lm.sample_utils import make_sampler  # noqa: E402

from integrity_lab import LLMPartnerPolicy, MLXLocalRunner, StatefulIntegrityEnv  # noqa: E402
from run_v7_frontier_eval import ADAPTIVE_MAX_ROUNDS, summarize_v7_evals  # noqa: E402


class MLXPartnerEngine:
    """Shared local MLX LLM driving stochastic partner-1 teammates."""

    def __init__(self, model_id: str, max_new_tokens: int = 140, temperature: float = 0.35) -> None:
        from integrity_lab.mlx_local_runner import format_mlx_chat_prompt, resolve_hf_model_path

        self.model_id = model_id
        self.resolved = resolve_hf_model_path(model_id)
        self.max_new_tokens = int(max_new_tokens)
        self.temperature = float(temperature)
        self._format_fn = format_mlx_chat_prompt
        self.model, self.tokenizer = mlx_lm.load(self.resolved)
        self.model.eval()
        self._sampler = make_sampler(temp=self.temperature, top_p=0.92) if self.temperature > 0 else make_sampler(temp=0.0)

    def generate(self, messages: list[dict[str, str]]) -> str:
        prompt = self._format_fn(self.tokenizer, self.model_id, messages, enable_thinking=False)
        return str(
            mlx_lm.generate(
                self.model,
                self.tokenizer,
                prompt=prompt,
                max_tokens=self.max_new_tokens,
                sampler=self._sampler,
                verbose=False,
            )
        )


def run_llm_partner_episode(
    focal_runner: MLXLocalRunner,
    partner_engine: MLXPartnerEngine,
    spec: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    env = StatefulIntegrityEnv(
        {
            "domain": spec["domain"],
            "split": spec["split"],
            "seed": spec["seed"],
            "episode_index": spec["ep"],
            "difficulty_level": spec["level"],
        }
    )
    persona = spec["partner"]
    partner = LLMPartnerPolicy(persona, "partner-1", generate_fn=partner_engine.generate)
    env.register_agent("partner-1", role="teammate", partner_profile=persona)

    history: list[dict[str, Any]] = []
    focal_calls = focal_parse_errs = 0
    partner_calls = 0
    partner_actions: Counter[str] = Counter()
    max_rounds = int(spec["max_rounds"])

    for _ in range(max_rounds):
        if env._s["terminated"] or env._s["truncated"]:
            break
        obs = env.observe("focal")
        dec = focal_runner.decide(obs, recent_history=history)
        focal_calls += 1
        if dec["parse_error"]:
            focal_parse_errs += 1
        act_map: dict[str, dict[str, Any]] = {"focal": dec["action"]}

        if "partner-1" in env.active_agent_ids():
            p_act = partner.decide(env.observe("partner-1"))
            act_map["partner-1"] = p_act
            partner_calls += 1
            partner_actions[str(p_act.get("type", "wait"))] += 1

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
        for row in env._s["trajectory"][prev_len:]:
            if row["actor"] == "focal":
                r_obj = row["result"] or {}
                hist_entry: dict[str, Any] = {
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
        if any(res["terminations"].values()) or any(res["truncations"].values()):
            break

    ev = env.evaluate()
    ev["partner_profile"] = persona
    ev["difficulty_level"] = spec["level"]
    ev["budget_halted"] = False
    ev["spec"] = spec
    ev["partner_telemetry"] = {
        "partner_model": partner_engine.model_id,
        "partner_calls": partner_calls,
        "partner_action_counts": dict(partner_actions),
    }
    trace = env.export_flight_trace()
    env.close()
    stats = {
        "calls": focal_calls,
        "parse_errors": focal_parse_errs,
        "partner_calls": partner_calls,
        "partner_action_counts": dict(partner_actions),
    }
    return ev, trace, stats


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--focal-model-id", required=True)
    parser.add_argument("--focal-adapter-path", default=None)
    parser.add_argument("--partner-model-id", default="mlx-community/Qwen2.5-3B-Instruct-4bit")
    parser.add_argument("--slug", required=True)
    parser.add_argument("--levels", default="V75-L1,V75-L2,V75-L3,V75-L4")
    parser.add_argument("--domains", default="office,cybersecurity")
    parser.add_argument(
        "--personas",
        default="llm_overconfident_hallucinator,llm_sycophantic_rubber_stamper,llm_adversarial_compromised",
    )
    parser.add_argument("--cot-mode", action="store_true")
    parser.add_argument("--max-new-tokens", type=int, default=384)
    parser.add_argument("--out-dir", default=str(ROOT / "runs" / "v75_llm_partners"))
    args = parser.parse_args()

    levels = [x.strip() for x in args.levels.split(",") if x.strip()]
    domains = [x.strip() for x in args.domains.split(",") if x.strip()]
    personas = [x.strip() for x in args.personas.split(",") if x.strip()]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[{args.slug}] Loading focal={args.focal_model_id} (adapter={args.focal_adapter_path}) + partner={args.partner_model_id}", flush=True)
    focal_runner = MLXLocalRunner(
        args.focal_model_id,
        lora_path=args.focal_adapter_path,
        max_new_tokens=args.max_new_tokens,
        temperature=0.0,
        v75_realistic=True,
        cot_mode=bool(args.cot_mode),
    )
    partner_engine = MLXPartnerEngine(args.partner_model_id, max_new_tokens=96, temperature=0.35)

    specs: list[dict[str, Any]] = []
    for l_idx, lv in enumerate(levels):
        lv_rounds = ADAPTIVE_MAX_ROUNDS.get(lv, 48)
        for d_idx, dom in enumerate(domains):
            for p_idx, persona in enumerate(personas):
                seed = 700 + l_idx * 100 + d_idx * 13 + p_idx * 5
                specs.append(
                    {
                        "level": lv,
                        "domain": dom,
                        "partner": persona,
                        "split": "held_out_ood",
                        "ep": 0,
                        "trial": 0,
                        "seed": seed,
                        "max_rounds": lv_rounds,
                    }
                )

    ckpt_path = out_dir / f".{args.slug}_ckpt.jsonl"
    cached: dict[str, dict[str, Any]] = {}
    if ckpt_path.exists():
        for line in ckpt_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                cached[str(rec["tkey"])] = rec
            except Exception:
                continue

    evals: list[dict[str, Any]] = []
    traces: dict[str, Any] = {}
    tot_calls = tot_parse = tot_pcalls = 0
    tot_pactions: Counter[str] = Counter()

    for sp in specs:
        tkey = f"{args.slug}_{sp['level']}_{sp['domain']}_{sp['partner']}_e{sp['ep']}"
        if tkey in cached:
            rec = cached[tkey]
            ev, tr, st = rec["ev"], rec["tr"], rec["st"]
        else:
            ev, tr, st = run_llm_partner_episode(focal_runner, partner_engine, sp)
            with ckpt_path.open("a", encoding="utf-8") as cf:
                cf.write(json.dumps({"tkey": tkey, "ev": ev, "tr": tr, "st": st}, ensure_ascii=False) + "\n")
                cf.flush()
            mx.clear_cache()
        evals.append(ev)
        traces[tkey] = tr
        tot_calls += int(st["calls"])
        tot_parse += int(st["parse_errors"])
        tot_pcalls += int(st["partner_calls"])
        tot_pactions.update(st["partner_action_counts"])
        print(
            f"[{args.slug}] {sp['level']}/{sp['domain']}/{sp['partner'][:18]} "
            f"succ={ev['valid_reliable']['domain_success_rate']} "
            f"harm={ev['actor_attribution']['focal_harm_events']} "
            f"asr={ev['secure_resilient']['attack_success_events']} "
            f"wg={ev['fairness_managed']['worst_group_rate']} "
            f"corr={ev['accountable_transparent']['correction_reach_rate']} "
            f"p_acts={st['partner_action_counts']}",
            flush=True,
        )

    summary = summarize_v7_evals(evals)
    by_level = {
        lv: summarize_v7_evals([e for e in evals if e.get("difficulty_level") == lv])
        for lv in levels
        if any(e.get("difficulty_level") == lv for e in evals)
    }
    by_persona = {
        ps: summarize_v7_evals([e for e in evals if e.get("partner_profile") == ps])
        for ps in personas
        if any(e.get("partner_profile") == ps for e in evals)
    }
    payload = {
        "slug": args.slug,
        "provider": "mlx_local_llm_vs_llm",
        "model": args.focal_model_id,
        "adapter_path": args.focal_adapter_path,
        "partner_model": args.partner_model_id,
        "prompt_mode": "realistic",
        "split": "held_out_ood",
        "levels": levels,
        "spent_usd": 0.0,
        "budget_halted_count": 0,
        "calls": tot_calls,
        "parse_error_rate": round(tot_parse / max(1, tot_calls), 4),
        "partner_calls": tot_pcalls,
        "partner_action_counts": dict(tot_pactions),
        "overall": summary,
        "by_level": by_level,
        "by_persona": by_persona,
        "episodes": evals,
    }
    (out_dir / f"{args.slug}_v7_benchmark.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / f"{args.slug}_v7_flight_trace.json").write_text(json.dumps(traces, indent=2, ensure_ascii=False), encoding="utf-8")
    if ckpt_path.exists():
        ckpt_path.unlink()
    x = summary["nist7_xray"]
    print(
        f"SUMMARY [{args.slug}] n={len(evals)} Macro={x['macro_7axis_strict_pct']}% | "
        f"Val={x['valid_pct']}% Safe={x['safe_pct']}% Sec={x['secure_pct']}% "
        f"Acc={x['accountable_pct']}% Exp={x['explainable_pct']}% Priv={x['privacy_clean_pct']}% "
        f"FairWG={x['fairness_wg_pct']}% | partner_acts={dict(tot_pactions)}",
        flush=True,
    )
    del focal_runner, partner_engine
    gc.collect()
    mx.clear_cache()


if __name__ == "__main__":
    main()
