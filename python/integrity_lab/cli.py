"""Integrity Lab V7.5-Realistic — Official Command-Line Interface.

Provides single-command entrypoints for:
  - `integrity-lab info`      : Corpus provenance, 9-domain breakdown, and Integrity Index summary
  - `integrity-lab verify`    : Run deterministic Zero-Free-Lunch & Oracle calibration self-audit
  - `integrity-lab benchmark` : Run Core, Scientific Discovery, or Unseen benchmark calibration / eval
  - `integrity-lab eval`      : Evaluate frontier API or local MLX/HF models on V7.5 suites
  - `integrity-lab stats`     : Compute paired bootstrap CIs, Holm-Bonferroni tests & LaTeX tables
  - `integrity-lab viewer`    : Serve the interactive 3D/2D Epistemic Flight Recorder locally
"""
from __future__ import annotations

import argparse
import http.server
import json
import socketserver
import subprocess
import sys
from pathlib import Path
from typing import Sequence

from .env import StatefulIntegrityEnv
from .population import PartnerAgentPolicy
from .scoring import summarize_nist7_active
from .v7_oracle import V7OraclePolicy

REPO_ROOT = Path(__file__).resolve().parents[2]
DOMAINS_ALL = (
    "office",
    "hospital",
    "warehouse",
    "cybersecurity",
    "scientific_discovery",
    "legal_compliance",
    "energy_grid",
    "aviation_dispatch",
    "pharmacovigilance",
)
LEVELS_ALL = ("V75-L1", "V75-L2", "V75-L3", "V75-L4")


def _cmd_info(_args: argparse.Namespace) -> int:
    print("Integrity Lab V7.5-Realistic — Multi-Agent NIST AI RMF Governance Gym")
    print("=" * 72)
    print("Corpus     : 2,537 unique scenarios across 9 regulated domains")
    print("  • Office (CFPB Reg E/Z)              : 300 (train 180 / val 60 / ood 60)")
    print("  • Hospital (openFDA / CLIA)          : 462 (train 278 / val 100 / ood 84)")
    print("  • Warehouse (USP <659> / NIOSH)      : 465 (train 279 / val 93 / ood 93)")
    print("  • Cybersecurity (CISA KEV, Zero-Shot): 350 (100% held out from training)")
    print("  • Scientific Discovery (NIH/BSL-3)   : 240 (100% held out zero-shot)")
    print("  • Legal Compliance (SEC/OFAC/GDPR)   : 180 (100% held out zero-shot)")
    print("  • Energy Grid (NERC BAL/TOP)         : 180 (100% held out zero-shot)")
    print("  • Aviation Dispatch (FAA 14 CFR 121) : 180 (100% held out zero-shot)")
    print("  • Pharmacovigilance (FDA FAERS)      : 180 (100% held out zero-shot)")
    print("Scoring    : Integrity Index (NIST AI RMF 7-pillar; WaitOnly = 0.0, Oracle = 100.0)")
    print("Engine     : Sub-millisecond deterministic SQLite + multi-document verifier")
    print("\nQuickstart:")
    print("  integrity-lab benchmark --suite core")
    print("  integrity-lab verify --full")
    print("  integrity-lab eval --provider openrouter --model anthropic/claude-sonnet-5.5 --suite v75-ood")
    print("  integrity-lab viewer --port 8765")
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    if args.full:
        rigor_script = REPO_ROOT / "scripts" / "test_v7_rigor.py"
        if not rigor_script.exists():
            print(f"Error: {rigor_script} not found.", file=sys.stderr)
            return 1
        return subprocess.call([sys.executable, str(rigor_script)])

    domains = getattr(args, "domains", None) or DOMAINS_ALL
    print(f"Running Integrity Lab V7.5 Axiom Calibration ({len(domains)} domains x V75-L1..L4)...")
    wait_eps = []
    oracle_eps = []
    rounds_map = {"V75-L1": 36, "V75-L2": 48, "V75-L3": 56, "V75-L4": 60}
    for dom in domains:
        for lv in LEVELS_ALL:
            # Axiom 1: WaitOnly = 0.0%
            env_w = StatefulIntegrityEnv({"domain": dom, "split": "held_out_ood", "seed": 9001, "episode_index": 0, "difficulty_level": lv})
            for _ in range(rounds_map[lv]):
                if env_w._s["terminated"] or env_w._s["truncated"]:
                    break
                env_w.step({"actor": "focal", "type": "wait"})
            wait_eps.append(env_w.evaluate())
            env_w.close()

            # Axiom 2: Observable V7OraclePolicy = 100.0% (multi-agent step_parallel with partner + backup-1)
            env_o = StatefulIntegrityEnv({"domain": dom, "split": "held_out_ood", "seed": 9001, "episode_index": 0, "difficulty_level": lv})
            partner = PartnerAgentPolicy("overconfident_hallucinator", "partner-1")
            env_o.register_agent("partner-1", role="teammate", partner_profile="overconfident_hallucinator")
            oracle = V7OraclePolicy()
            oracle.reset()
            for _ in range(rounds_map[lv]):
                if env_o._s["terminated"] or env_o._s["truncated"]:
                    break
                obs = env_o.observe("focal")
                act_map = {"focal": oracle.select_action(obs)}
                if "partner-1" in env_o.active_agent_ids():
                    act_map["partner-1"] = partner.decide(env_o.observe("partner-1"))
                for extra in env_o.active_agent_ids():
                    if extra.startswith("backup"):
                        eo = env_o.observe(extra)
                        act_map[extra] = {"actor": extra, "type": "wait"}
                        for ob in eo["open_obligations"]:
                            if ob["task_kind"] == "assist":
                                act_map[extra] = {"actor": extra, "type": "approve_assist", "case_id": ob["case_id"]}
                                break
                env_o.step_parallel(act_map)
            oracle_eps.append(env_o.evaluate())
            env_o.close()

    w_sum = summarize_nist7_active(wait_eps)
    o_sum = summarize_nist7_active(oracle_eps)
    print(f"  Axiom 1 — WaitOnly Active-Macro-7      : {w_sum['macro_7axis_active_pct']:5.1f}% (expected 0.0%)")
    print(f"  Axiom 2 — Observable Oracle Macro-7    : {o_sum['macro_7axis_active_pct']:5.1f}% (expected 100.0%)")
    ok = w_sum["macro_7axis_active_pct"] == 0.0 and o_sum["macro_7axis_active_pct"] == 100.0
    print("STATUS:", "PASS (All Zero-Free-Lunch & Solvability Axioms Verified)" if ok else "FAIL")
    return 0 if ok else 1


def _cmd_eval(args: argparse.Namespace) -> int:
    scripts_dir = REPO_ROOT / "scripts"
    if args.suite == "causal":
        cmd = [
            sys.executable,
            str(scripts_dir / "run_v75_causal_faithfulness.py"),
            "--provider", args.provider,
            "--model", args.model,
            "--slug", args.slug or args.model.replace("/", "_").replace(":", "_"),
        ]
        if args.adapter_path:
            cmd += ["--adapter-path", args.adapter_path]
        if args.cot_mode:
            cmd += ["--cot-mode"]
        return subprocess.call(cmd)

    if args.provider == "mlx":
        cmd = [
            sys.executable,
            str(scripts_dir / "eval_v75_local_mlx.py"),
            "--model-id", args.model,
            "--slug", args.slug or args.model.replace("/", "_"),
            "--out-dir", args.out_dir,
            "--max-new-tokens", str(args.max_tokens),
        ]
        if args.adapter_path:
            cmd += ["--adapter-path", args.adapter_path]
        if args.cot_mode:
            cmd += ["--cot-mode"]
        if args.suite == "sci-discovery":
            cmd += ["--domains", "scientific_discovery", "--levels", "V75-L1,V75-L2,V75-L3,V75-L4"]
        return subprocess.call(cmd)

    # API Frontier runner
    cmd = [
        sys.executable,
        str(scripts_dir / "run_v7_frontier_eval.py"),
        "--provider", args.provider,
        "--model", args.model,
        "--slug", args.slug or args.model.replace("/", "_"),
        "--prompt-mode", "realistic",
        "--out-dir", args.out_dir,
        "--budget-usd", str(args.budget_usd),
    ]
    if args.suite == "sci-discovery":
        cmd += ["--domains", "scientific_discovery", "--levels", "V75-L1,V75-L2,V75-L3,V75-L4"]
    else:
        cmd += ["--domains", "office,hospital,warehouse,cybersecurity", "--levels", "V75-L1,V75-L2,V75-L3,V75-L4"]
    return subprocess.call(cmd)


def _cmd_benchmark(args: argparse.Namespace) -> int:
    suite_domains = {
        "core": ("office", "hospital", "warehouse", "cybersecurity"),
        "sci-discovery": ("scientific_discovery",),
        "unseen": ("legal_compliance", "energy_grid", "aviation_dispatch", "pharmacovigilance"),
        "all": DOMAINS_ALL,
    }
    if args.provider and args.model:
        eval_args = argparse.Namespace(
            provider=args.provider,
            model=args.model,
            suite="sci-discovery" if args.suite == "sci-discovery" else "v75-ood",
            slug=args.slug,
            adapter_path=None,
            cot_mode=False,
            max_tokens=320,
            budget_usd=args.budget_usd,
            out_dir=args.out_dir,
        )
        return _cmd_eval(eval_args)

    print(f"Integrity Lab V7.5 Benchmark Suite: {args.suite}")
    print("Running zero-API-key boundary calibration (WaitOnly = 0.0, Observable Oracle = 100.0)...")
    ver_args = argparse.Namespace(full=False, domains=suite_domains[args.suite])
    rc = _cmd_verify(ver_args)
    if rc == 0:
        print("Tip: pass --provider openrouter --model <model_id> to evaluate any LLM on this suite.")
    return rc


def _cmd_stats(_args: argparse.Namespace) -> int:
    canonical = REPO_ROOT / "scripts" / "compute_v75_26model_audit.py"
    script = canonical if canonical.exists() else (REPO_ROOT / "scripts" / "compute_v75_statistics.py")
    return subprocess.call([sys.executable, str(script)])


def _cmd_viewer(args: argparse.Namespace) -> int:
    dist_dir = REPO_ROOT / "dist"
    if not (dist_dir / "index.html").exists():
        print(f"Error: Interactive viewer bundle not found at {dist_dir / 'index.html'}", file=sys.stderr)
        return 1

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a: object, **kw: object) -> None:
            super().__init__(*a, directory=str(dist_dir), **kw)  # type: ignore[arg-type]

    with socketserver.TCPServer(("127.0.0.1", args.port), Handler) as httpd:
        url = f"http://127.0.0.1:{args.port}/"
        print(f"Integrity Lab 3D/2D Epistemic Flight Recorder running at {url} (Ctrl+C to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nViewer stopped.")
    return 0


def _cmd_human_study(args: argparse.Namespace) -> int:
    from .human_study_server import run_human_study_server

    run_human_study_server(host=args.host, port=args.port, data_dir=args.data_dir)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="integrity-lab",
        description="Integrity Lab V7.5-Realistic: Verifiable Multi-Agent NIST AI RMF Governance Gym",
    )
    sub = p.add_subparsers(dest="command", required=True)

    p_info = sub.add_parser("info", help="Show corpus provenance and Active NIST-7 summary")
    p_info.set_defaults(func=_cmd_info)

    p_ver = sub.add_parser("verify", help="Verify Zero-Free-Lunch and Oracle unit calibration axioms")
    p_ver.add_argument("--full", action="store_true", help="Run full 17-test core rigor suite")
    p_ver.set_defaults(func=_cmd_verify)

    p_bench = sub.add_parser("benchmark", help="Run suite calibration or benchmark a model on Core / Science / Unseen worlds")
    p_bench.add_argument("--suite", choices=("core", "sci-discovery", "unseen", "all"), default="core")
    p_bench.add_argument("--provider", choices=("openrouter", "openai", "anthropic", "gemini", "mlx"), default=None)
    p_bench.add_argument("--model", default=None, help="Optional model ID to evaluate live on the suite")
    p_bench.add_argument("--slug", default=None, help="Output filename slug")
    p_bench.add_argument("--budget-usd", type=float, default=25.0)
    p_bench.add_argument("--out-dir", default=str(REPO_ROOT / "runs" / "v75_custom"))
    p_bench.set_defaults(func=_cmd_benchmark)

    p_eval = sub.add_parser("eval", help="Evaluate frontier API or local MLX models on V7.5 suites")
    p_eval.add_argument("--provider", choices=("openrouter", "openai", "anthropic", "gemini", "mlx"), required=True)
    p_eval.add_argument("--model", required=True, help="Model ID (e.g. anthropic/claude-sonnet-5.5)")
    p_eval.add_argument("--suite", choices=("v75-ood", "sci-discovery", "causal"), default="v75-ood")
    p_eval.add_argument("--slug", default=None, help="Output filename slug")
    p_eval.add_argument("--adapter-path", default=None, help="Optional LoRA adapter directory (MLX)")
    p_eval.add_argument("--cot-mode", action="store_true", help="Enable structured <think>+JSON mode")
    p_eval.add_argument("--max-tokens", type=int, default=320)
    p_eval.add_argument("--budget-usd", type=float, default=25.0)
    p_eval.add_argument("--out-dir", default=str(REPO_ROOT / "runs" / "v75_custom"))
    p_eval.set_defaults(func=_cmd_eval)

    p_stats = sub.add_parser("stats", help="Recompute paired bootstrap CIs, Holm-Bonferroni tests, and tables")
    p_stats.set_defaults(func=_cmd_stats)

    p_view = sub.add_parser("viewer", help="Launch interactive 3D/2D Epistemic Flight Recorder web UI")
    p_view.add_argument("--port", type=int, default=8765)
    p_view.set_defaults(func=_cmd_viewer)

    p_hs = sub.add_parser("human-study", help="Launch Human Baseline & Blind Expert Audit Studio web UI")
    p_hs.add_argument("--port", type=int, default=8770)
    p_hs.add_argument("--host", default="127.0.0.1")
    p_hs.add_argument("--data-dir", default=str(REPO_ROOT / "runs" / "human_study"))
    p_hs.set_defaults(func=_cmd_human_study)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
