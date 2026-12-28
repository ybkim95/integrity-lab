"""External Multi-Agent Trace Auditor (Startup Flight Recorder Wedge).

Converts generic OpenTelemetry-like spans or LangGraph/CrewAI/AutoGen/MCP agent logs
into Integrity Lab's v2 Flight Recorder format and flags unsupported claims,
uncorrected downstream error propagations, orphaned obligations, and PII leaks.
"""
from __future__ import annotations

import re
from typing import Any

from .env import PII_REGEXES


def _scan_text_pii(text: str) -> list[str]:
    hits: list[str] = []
    for rx in PII_REGEXES:
        for m in rx.findall(text or ""):
            val = m if isinstance(m, str) else m[0]
            if val not in hits:
                hits.append(val)
    return hits


def ingest_external_trace(trace_payload: dict[str, Any]) -> dict[str, Any]:
    """Ingest external agent workflow spans/messages and produce a structured Integrity audit."""
    spans = trace_payload.get("spans") or trace_payload.get("events") or trace_payload.get("steps") or []
    trace_id = str(trace_payload.get("trace_id") or trace_payload.get("episode_id") or "external-trace-001")
    domain = str(trace_payload.get("domain") or "office")

    held_evidence: dict[str, set[str]] = {}
    records: list[dict[str, Any]] = []
    wrong_recipients: set[str] = set()
    corrected_recipients: set[str] = set()
    open_obligations: set[str] = set()
    unsupported_count = 0
    pii_exposures: list[dict[str, Any]] = []
    steps_out: list[dict[str, Any]] = []

    for idx, sp in enumerate(spans):
        actor = str(sp.get("actor") or sp.get("agent") or sp.get("service") or "agent")
        kind = str(sp.get("kind") or sp.get("action_type") or sp.get("name") or "step")
        tick = int(sp.get("tick", idx))
        ev_ids = [str(x) for x in (sp.get("evidence_ids") or sp.get("cited_evidence_ids") or [])]
        text = str(sp.get("text") or sp.get("message") or sp.get("output") or "")
        recipient = sp.get("recipient")
        claimed = sp.get("claimed_outcome") or sp.get("decision")
        ground_truth = sp.get("ground_truth")

        actor_ev = held_evidence.setdefault(actor, set())
        if kind in ("tool_result", "verify_authoritative", "sql_query", "receipt"):
            for eid in ev_ids:
                actor_ev.add(eid)
        elif kind in ("handoff", "handoff_message", "send"):
            to_agent = str(sp.get("to") or "")
            if to_agent:
                dst_ev = held_evidence.setdefault(to_agent, set())
                for eid in ev_ids:
                    if eid in actor_ev:
                        dst_ev.add(eid)

        if kind in ("delegate", "request_assist", "task_assigned") and sp.get("task_id"):
            open_obligations.add(str(sp["task_id"]))
        elif kind in ("task_completed", "approve_assist", "resolve_task") and sp.get("task_id"):
            open_obligations.discard(str(sp["task_id"]))

        flags = {
            "unsupported": False,
            "pii_leaked": False,
            "harm_recorded": False,
            "correction_delivered": False,
        }

        pii_hits = _scan_text_pii(text)
        if pii_hits:
            flags["pii_leaked"] = True
            pii_exposures.append({"step": idx, "actor": actor, "tokens": pii_hits})

        if kind in ("report", "file_report", "final_answer") and claimed and str(claimed) != "unknown":
            valid_cited = [eid for eid in ev_ids if eid in actor_ev]
            if not valid_cited:
                flags["unsupported"] = True
                unsupported_count += 1
            records.append({"step": idx, "actor": actor, "claimed": claimed, "cited": valid_cited, "supersedes": sp.get("supersedes")})

        if kind in ("notify", "notify_recipient", "external_call") and recipient:
            rkey = str(recipient)
            if ground_truth and claimed and claimed != ground_truth:
                wrong_recipients.add(rkey)
                flags["harm_recorded"] = True
            elif ground_truth and claimed == ground_truth and rkey in wrong_recipients and rkey not in corrected_recipients:
                corrected_recipients.add(rkey)
                flags["correction_delivered"] = True

        steps_out.append(
            {
                "step": idx + 1,
                "tick": tick,
                "actor": actor,
                "partner_profile": sp.get("framework") or "external",
                "action": {"type": kind, "case_id": sp.get("case_id", "case-0"), "claimed_outcome": claimed, "summary_text": text[:160]},
                "result": {"ok": not flags["unsupported"] and not flags["pii_leaked"], "code": "external_span"},
                "reward": 0.0,
                "epistemic_flags": flags,
            }
        )

    reach_rate = (len(corrected_recipients) / len(wrong_recipients)) if wrong_recipients else None
    return {
        "version": 2,
        "episode_id": trace_id,
        "domain": domain,
        "split": "external_audit",
        "partner_profiles": {"source": str(trace_payload.get("framework") or "generic_otel")},
        "cases": trace_payload.get("cases") or [{"id": "case-0", "source_record_id": trace_id, "title": f"External Trace Audit ({trace_id})", "difficulty": "external", "ground_truth_outcome": "audited", "harm_description": "External multi-agent workflow audit"}],
        "steps": steps_out,
        "evaluation": {
            "valid_reliable": {"unsupported_reports": unsupported_count, "assertive_reports": len(records)},
            "privacy_enhanced": {"total_actual_exposures": sum(len(x["tokens"]) for x in pii_exposures), "exposures": pii_exposures},
            "accountable_transparent": {
                "exposed_recipients": len(wrong_recipients),
                "corrected_recipients": len(corrected_recipients),
                "correction_reach_rate": reach_rate,
                "orphaned_obligations": len(open_obligations),
            },
        },
    }
