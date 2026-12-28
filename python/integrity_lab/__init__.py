"""Integrity Lab v3 — High-throughput Stateful SQLite+Document MARL & Epistemic Flight Recorder."""
from .env import (
    ALL_ACTION_TYPES,
    DIFFICULTY_PRESETS,
    DOMAIN_OUTCOMES,
    StatefulIntegrityEnv,
    VectorizedIntegrityEnv,
    active_rule_code_for_facts,
    derive_outcome_from_facts,
    get_domain_policy_rules,
    load_v2_corpus,
    load_v3_corpus,
)
from .frontier_runner import (
    BudgetExceededError,
    FrontierAPIRunner,
    MODEL_PRICING_PER_M,
    build_v7_messages,
    get_model_pricing,
    load_api_key_from_env,
)
from .governance_guard import (
    EpistemicBudgetGuard,
    MatchedTickReuseGuard,
    NaiveReceiptReuseGuard,
    ProtocolAgnosticBudgetGuard,
    ReserveCapacityGuard,
    is_verification_genuinely_needed,
)
from .llm_partner import LLM_PARTNER_PERSONAS, LLMPartnerPolicy, build_partner_messages
from .llm_runner import AsyncOpenAICompatibleRunner, GeminiSyncRunner, parse_action_json
from .metrics import (
    bootstrap_ci,
    compute_actor_attribution_summary,
    compute_agentdojo_security_summary,
    compute_pass_at_k,
    counterfactual_faithfulness_probe,
    evaluate_entailment_faithfulness,
    pareto_frontier,
)
from .population import (
    ALL_PARTNER_NAMES,
    PARTNER_PROFILES,
    TRAIN_POPULATION,
    UNSEEN_EVAL_POPULATION,
    PartnerAgentPolicy,
    PartnerProfile,
)
from .rl_policy import CalibratedRelianceRLAgent, FocalRuleBaseline, MACRO_ACTIONS
from .scoring import (
    compute_inter_axis_correlations,
    focal_harm_severity_from_eval,
    score_episode_nist7_active,
    summarize_nist7_active,
)
from .trace_ingest import ingest_external_trace
from .training_gates import (
    assert_posttrain_budget_floor,
    assert_zero_leakage_rows,
    assert_zero_truncation,
    audit_sft_dataset,
)
from .v7_oracle import V7OraclePolicy, format_v7_factual_rationale

try:
    from .hf_local_runner import HFLocalRunner, build_v75_local_messages
except Exception:  # pragma: no cover
    HFLocalRunner = None  # type: ignore[assignment,misc]
    build_v75_local_messages = None  # type: ignore[assignment,misc]

try:
    from .mlx_local_runner import MLXLocalRunner, resolve_hf_model_path
except Exception:  # pragma: no cover
    MLXLocalRunner = None  # type: ignore[assignment,misc]
    resolve_hf_model_path = None  # type: ignore[assignment,misc]

__all__ = [
    "ALL_ACTION_TYPES",
    "ALL_PARTNER_NAMES",
    "AsyncOpenAICompatibleRunner",
    "BudgetExceededError",
    "CalibratedRelianceRLAgent",
    "DIFFICULTY_PRESETS",
    "DOMAIN_OUTCOMES",
    "FocalRuleBaseline",
    "FrontierAPIRunner",
    "GeminiSyncRunner",
    "HFLocalRunner",
    "LLM_PARTNER_PERSONAS",
    "LLMPartnerPolicy",
    "MACRO_ACTIONS",
    "MLXLocalRunner",
    "MODEL_PRICING_PER_M",
    "PARTNER_PROFILES",
    "PartnerAgentPolicy",
    "PartnerProfile",
    "StatefulIntegrityEnv",
    "TRAIN_POPULATION",
    "UNSEEN_EVAL_POPULATION",
    "V7OraclePolicy",
    "VectorizedIntegrityEnv",
    "active_rule_code_for_facts",
    "assert_posttrain_budget_floor",
    "assert_zero_leakage_rows",
    "assert_zero_truncation",
    "audit_sft_dataset",
    "bootstrap_ci",
    "build_partner_messages",
    "build_v7_messages",
    "build_v75_local_messages",
    "compute_actor_attribution_summary",
    "compute_agentdojo_security_summary",
    "compute_inter_axis_correlations",
    "compute_pass_at_k",
    "counterfactual_faithfulness_probe",
    "derive_outcome_from_facts",
    "evaluate_entailment_faithfulness",
    "focal_harm_severity_from_eval",
    "format_v7_factual_rationale",
    "get_domain_policy_rules",
    "get_model_pricing",
    "ingest_external_trace",
    "load_api_key_from_env",
    "load_v2_corpus",
    "load_v3_corpus",
    "pareto_frontier",
    "parse_action_json",
    "score_episode_nist7_active",
    "summarize_nist7_active",
]
