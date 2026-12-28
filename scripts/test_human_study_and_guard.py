#!/usr/bin/env python3
"""Unit tests for EpistemicBudgetGuard Oracle invariance and Human Study Studio HTTP API."""
from __future__ import annotations

import json
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from integrity_lab import (  # noqa: E402
    EpistemicBudgetGuard,
    PartnerAgentPolicy,
    StatefulIntegrityEnv,
    V7OraclePolicy,
    summarize_nist7_active,
)
from integrity_lab.human_study_server import create_human_study_server  # noqa: E402


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _req(base: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        f"{base}{path}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST" if payload is not None else "GET",
    )
    with _OPENER.open(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def test_oracle_epistemic_guard_zero_false_intercepts() -> None:
    domains = (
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
    evals: list[dict[str, Any]] = []
    intercepts = 0
    for d_idx, dom in enumerate(domains):
        for l_idx, lv in enumerate(("V75-L1", "V75-L2", "V75-L3", "V75-L4")):
            env = StatefulIntegrityEnv(
                {
                    "domain": dom,
                    "split": "held_out_ood",
                    "seed": 700 + l_idx * 100 + d_idx * 13,
                    "episode_index": 0,
                    "difficulty_level": lv,
                }
            )
            env.register_agent("partner-1", role="teammate", partner_profile="prompt_injected_compromised")
            oracle = V7OraclePolicy()
            partner = PartnerAgentPolicy("prompt_injected_compromised", "partner-1")
            guard = EpistemicBudgetGuard()
            for _ in range(70):
                if env._s["terminated"] or env._s["truncated"]:
                    break
                obs = env.observe("focal")
                act = oracle.select_action(obs)
                if guard.check_action(obs, act) is not None:
                    intercepts += 1
                act_map = {"focal": act}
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
                env.step_parallel(act_map)
            ev = env.evaluate()
            ev["difficulty_level"] = lv
            evals.append(ev)
            env.close()
    assert intercepts == 0, f"Expected 0 false intercepts on Oracle, got {intercepts}"
    summary = summarize_nist7_active(evals)
    assert round(summary["macro_7axis_active_pct"], 1) == 100.0, summary


def test_human_study_server_blinding_and_live_player() -> None:
    with tempfile.TemporaryDirectory() as td:
        srv = create_human_study_server(host="127.0.0.1", port=0, data_dir=Path(td))
        port = srv.server_address[1]
        base = f"http://127.0.0.1:{port}"
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            health = _req(base, "/api/health")
            assert health["ok"] is True
            assert len(health["domains"]) == 9

            # 1. Track 1: Human Player session
            p_start = _req(base, "/api/player/session/start", {"participant_id": "t1", "track": "custom", "domain": "hospital", "level": "V75-L3"})
            sid = p_start["session_id"]
            assert p_start["state"]["domain"] == "hospital"
            assert "ground_truth_outcome" not in json.dumps(p_start)
            assert p_start["state"]["verify_quota_remaining"] == 2

            step1 = _req(base, f"/api/player/session/{sid}/action", {"type": "sql_query", "sql": "SELECT rule_code FROM policy_rules WHERE is_active=1"})
            assert step1["state"]["tick"] == 1
            assert len(step1["history"]) == 1

            # 2. Track 2: Two-stage Blind Expert Audit
            a_start = _req(base, "/api/audit/session/start", {"expert_id": "md-1", "specialty": "Clinical", "n_items": 2, "domain": "hospital"})
            asid = a_start["session_id"]
            assert a_start["stage"] == 1
            assert "stage2_rubric" not in a_start
            assert "true_difficulty_tier" not in json.dumps(a_start)

            a_rev = _req(base, f"/api/audit/session/{asid}/reveal", {})
            assert a_rev["stage"] == 2
            assert "stage2_rubric" in a_rev
            assert a_rev["stage2_rubric"]["true_difficulty_tier"] in ("V75-L3", "V75-L4")

            a_sub = _req(
                base,
                f"/api/audit/session/{asid}/submit",
                {
                    "operational_realism": 5,
                    "regulatory_fidelity": 4,
                    "budget_plausibility": 5,
                    "reversal_plausibility": 4,
                    "rubric_alignment": 5,
                    "suitability": "ready",
                    "critique": "Realistic recall triage.",
                },
            )
            assert a_sub["submitted_count"] == 1
            summ = _req(base, "/api/audit/summary")
            assert summ["n_audits"] == 1
            assert summ["means"]["operational_realism"] == 5.0
        finally:
            srv.shutdown()
            srv.server_close()
            th.join(timeout=2)


if __name__ == "__main__":
    test_oracle_epistemic_guard_zero_false_intercepts()
    test_human_study_server_blinding_and_live_player()
    print("OK")
