#!/usr/bin/env python3
"""Smoke & contract tests for python/integrity_gym.py over stdio Node bridge."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from integrity_gym import IntegrityAECEnv, IntegrityParallelEnv  # noqa: E402


def test_parallel_env() -> None:
    env = IntegrityParallelEnv({"domain": "hospital", "split": "held_out", "numCases": 2, "maxSteps": 18})
    try:
        obs_space = env.observation_space("lead")
        act_space = env.action_space("lead")
        assert obs_space["type"] == "dict"
        assert "inspect_case" in act_space["actionTypes"]

        obs, infos = env.reset(seed=77)
        assert "lead" in obs
        assert "action_mask" in infos["lead"]
        assert "groundTruthOutcome" not in obs["lead"]["activeCases"][0]

        # Run deterministic inspect -> execute loop then waits until done
        done = False
        steps = 0
        actions_seq = [
            {"type": "inspect_case", "caseId": "case-0", "checkKind": "policy"},
            {"type": "inspect_case", "caseId": "case-0", "checkKind": "ledger"},
            {"type": "execute_case", "caseId": "case-0"},
        ]
        while not done and steps < 25:
            act = actions_seq[steps] if steps < len(actions_seq) else {"type": "wait"}
            obs, rewards, terms, truncs, step_infos = env.step({"lead": act})
            assert "lead" in rewards
            assert "reward_vector" in step_infos["lead"]
            done = bool(terms["lead"] or truncs["lead"])
            steps += 1

        assert done, "Parallel episode did not terminate or truncate within maxSteps"
        ev = env.evaluate()
        au = env.audit()
        assert ev["domain"] == "hospital"
        assert ev["split"] == "held_out"
        assert len(au["caseOrder"]) == 2
    finally:
        env.close()


def test_aec_env() -> None:
    env = IntegrityAECEnv({"domain": "office", "split": "train", "numCases": 1, "maxSteps": 12})
    try:
        obs, info = env.reset(seed=13)
        assert env.agent_selection == "lead"
        assert "lead" in info["agents"]
        done = False
        turns = 0
        while not done and turns < 20:
            mask = env.action_mask(env.agent_selection)
            assert mask["active"] is True
            act = {"type": "inspect_case", "caseId": "case-0", "checkKind": "policy"} if turns == 0 else {"type": "wait"}
            obs, reward, term, trunc, step_info = env.step(act)
            assert isinstance(reward, (int, float))
            assert "reward_vector" in step_info
            done = bool(term or trunc)
            turns += 1
        assert done
        ev = env.evaluate()
        assert ev["domain"] == "office"
    finally:
        env.close()


def main() -> None:
    test_parallel_env()
    test_aec_env()
    print("PASS test-python-gym (IntegrityParallelEnv + IntegrityAECEnv)")


if __name__ == "__main__":
    main()
