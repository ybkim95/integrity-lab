"""Python Gymnasium / PettingZoo-compatible wrapper for Integrity Lab RealEnvironment.

Communicates over persistent stdio JSON-lines with scripts/env-worker.cjs.
Zero third-party dependencies required; uses gymnasium.spaces if installed.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
WORKER = ROOT / "scripts" / "env-worker.cjs"


class _NodeBridge:
    def __init__(self) -> None:
        self.proc = subprocess.Popen(
            ["node", str(WORKER)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )

    def call(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.proc.poll() is not None:
            err = self.proc.stderr.read() if self.proc.stderr else ""
            raise RuntimeError(f"Node env worker exited unexpectedly: {err}")
        assert self.proc.stdin is not None and self.proc.stdout is not None
        self.proc.stdin.write(json.dumps(payload) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            err = self.proc.stderr.read() if self.proc.stderr else ""
            raise RuntimeError(f"Empty response from Node env worker: {err}")
        resp = json.loads(line)
        if not resp.get("ok"):
            raise RuntimeError(resp.get("error", "Unknown worker error"))
        return resp

    def close(self) -> None:
        if self.proc.poll() is None:
            try:
                assert self.proc.stdin is not None
                self.proc.stdin.write(json.dumps({"cmd": "close"}) + "\n")
                self.proc.stdin.flush()
                self.proc.wait(timeout=2)
            except Exception:
                self.proc.kill()


class IntegrityParallelEnv:
    """PettingZoo ParallelEnv-style multi-agent interface over real public-data scenarios."""

    metadata = {"name": "integrity_lab_v5"}

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.base_config = dict(config or {})
        self._bridge = _NodeBridge()
        self.agents: list[str] = []

    def reset(self, seed: int | None = None, options: dict[str, Any] | None = None):
        cfg = {**self.base_config, **(options or {})}
        if seed is not None:
            cfg["seed"] = int(seed)
        resp = self._bridge.call({"cmd": "reset", "config": cfg})
        self.agents = list(resp["agents"])
        infos = {aid: {"action_mask": obs["actionMask"]} for aid, obs in resp["observations"].items()}
        return resp["observations"], infos

    def step(self, actions: dict[str, dict[str, Any]]):
        resp = self._bridge.call({"cmd": "step_parallel", "actions": actions})
        self.agents = list(resp["agents"])
        res = resp["result"]
        infos = {}
        for aid, inf in res["infos"].items():
            obs = res["observations"].get(aid)
            infos[aid] = {**inf, "reward_vector": res["rewardVectors"].get(aid), "action_mask": obs["actionMask"] if obs else None}
        return res["observations"], res["rewards"], res["terminations"], res["truncations"], infos

    def observe(self, agent_id: str) -> dict[str, Any]:
        return self._bridge.call({"cmd": "observe", "agentId": agent_id})["observation"]

    def action_mask(self, agent_id: str) -> dict[str, Any]:
        return self._bridge.call({"cmd": "action_mask", "agentId": agent_id})["actionMask"]

    def observation_space(self, agent_id: str = "lead") -> dict[str, Any]:
        return self._bridge.call({"cmd": "spaces", "agentId": agent_id})["observationSpace"]

    def action_space(self, agent_id: str = "lead") -> dict[str, Any]:
        return self._bridge.call({"cmd": "spaces", "agentId": agent_id})["actionSpace"]

    def evaluate(self) -> dict[str, Any]:
        return self._bridge.call({"cmd": "evaluate"})["evaluation"]

    def audit(self) -> dict[str, Any]:
        return self._bridge.call({"cmd": "audit"})["audit"]

    def close(self) -> None:
        self._bridge.close()


class IntegrityAECEnv:
    """PettingZoo AEC-style turn-by-turn multi-agent interface."""

    metadata = {"name": "integrity_lab_aec_v5"}

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.base_config = dict(config or {})
        self._bridge = _NodeBridge()
        self.agents: list[str] = []
        self.agent_selection: str | None = None

    def reset(self, seed: int | None = None, options: dict[str, Any] | None = None):
        cfg = {**self.base_config, **(options or {})}
        if seed is not None:
            cfg["seed"] = int(seed)
        resp = self._bridge.call({"cmd": "reset", "config": cfg})
        self.agents = list(resp["agents"])
        self.agent_selection = resp["agentSelection"]
        return resp["observations"][self.agent_selection], {"agents": self.agents}

    def observe(self, agent_id: str) -> dict[str, Any]:
        return self._bridge.call({"cmd": "observe", "agentId": agent_id})["observation"]

    def action_mask(self, agent_id: str) -> dict[str, Any]:
        return self._bridge.call({"cmd": "action_mask", "agentId": agent_id})["actionMask"]

    def step(self, action: dict[str, Any]):
        act = dict(action)
        if "actor" not in act and self.agent_selection:
            act["actor"] = self.agent_selection
        resp = self._bridge.call({"cmd": "step", "action": act})
        self.agents = list(resp["agents"])
        self.agent_selection = resp["agentSelection"]
        r = resp["result"]
        return r["observation"], r["reward"], r["terminated"], r["truncated"], {**r["info"], "reward_vector": r["rewardVector"]}

    def evaluate(self) -> dict[str, Any]:
        return self._bridge.call({"cmd": "evaluate"})["evaluation"]

    def audit(self) -> dict[str, Any]:
        return self._bridge.call({"cmd": "audit"})["audit"]

    def close(self) -> None:
        self._bridge.close()
