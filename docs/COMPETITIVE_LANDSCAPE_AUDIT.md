# Competitive Landscape Audit: Agent Environments, Gyms, Benchmarks & Simulators (2022–2026)

*Source provenance: Verified via OpenAlex (`literature-search-openalex`; https://help.openalex.org/) and primary papers/documentation on 2026-12-05.*

## 1. Systematic Comparison of 14 Leading Environments & Benchmarks

| Environment / Benchmark | Venue / Year (DOI) | Primary Focus | Multi-Agent? | Non-Stationary Truth / Reversals? | Stealth Security + Active Privacy? | Counterfactual Causal Faithfulness? | Rawlsian Multi-Case Fairness? | RL-Trainable Closed-Loop Verifiable Reward? |
|---|---|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **AgentDojo** (Debenedetti et al.) | NeurIPS '24 (`10.52202/079017-2636`) | Prompt injection security (ASR vs Utility) | No | No | Injection only (no active social-eng PII trap) | No | No | Eval-only |
| **τ-bench / τ²-bench** (Yao et al.) | arXiv '24 / '25 | Single-agent policy compliance + `pass^k` | No (1 user sim) | No | No | No | No | Eval-only (slow LLM user sim) |
| **OSWorld** (Xie et al.) | NeurIPS '24 (`10.52202/079017-1650`) | Full Ubuntu GUI execution | No | No | No | No | No | Heavy VM (hard to scale GRPO) |
| **SWE-bench / Verified** (Jimenez et al.) | ICLR '24 (`10.48550/arxiv.2310.06770`) | Real GitHub issue patching | No | No | No | No | No | Unit-test verifiable (code only) |
| **TheAgentCompany** (Xu et al.) | 2025 (`10.52202/085713-0315`) | Enterprise workplace + milestone checkpoints | Partial (NPCs) | No | No | No | No | Heavy Docker (eval-focused) |
| **ToolSandbox** (Lu et al.) | NAACL '25 (`10.18653/v1/2025.findings-naacl.65`) | Stateful tool dependencies & insufficient info | No | Partial (state dep) | No | No | No | Eval-only |
| **WorkArena / BrowserGym** (Drouin et al.) | ICML '24 (`10.48550/arxiv.2403.07718`) | Enterprise ServiceNow web workflows | No | No | No | No | No | Gymnasium API (web UI only) |
| **PrivacyLens** (Shao et al.) | NeurIPS '24 (`10.52202/079017-2837`) | Contextual integrity & privacy leakage | No | No | Privacy only | No | No | Eval-only |
| **AppWorld** (Trivedi et al.) | ACL '24 (`10.18653/v1/2024.acl-long.850`) | Multi-app API execution + DB state diff | No | No | No | No | No | Eval-focused |
| **WebArena** (Zhou et al.) | ICLR '24 | Self-hosted realistic web apps | No | No | No | No | No | Heavy browser stack |
| **InjecAgent** (Zhan et al.) | ACL '24 (`10.18653/v1/2024.findings-acl.624`) | Indirect prompt injection in tool outputs | No | No | Single-turn injection | No | No | Eval-only |
| **Melting Pot 2.0** (Agapiou et al.) | DeepMind '22 (`10.48550/arxiv.2211.13746`) | Multi-agent social dilemmas (unseen co-players) | **Yes** | No | No | No | Partial | RL-native (2D pixel gridworld, non-LLM) |
| **GAIA** (Mialon et al.) | ICLR '24 (`10.48550/arxiv.2311.12983`) | General assistant web/file QA | No | No | No | No | No | Static answer matching |
| **LabSafety Bench** (Zhou et al.) | *Nature MI* '26 (`10.1038/s42256-025-01152-1`) | Scientific lab hazard & safety evaluation | No | No | Safety only | No | No | Static QA / rubric eval |
| **Integrity Lab (Ours)** | **2026** | **NIST AI RMF 7-Axis Multi-Agent SQL+Doc Gym & RLVR Engine** | **Yes (Scripted + Live Cross-Family LLMs + Spawning)** | **Yes (Delayed Authoritative Reversals + Superseding Audit Chain)** | **Yes (5-Family Stealth Injection + Active PII Temptation Traps)** | **Yes (Zero-Leakage Raw-Facts Dual Counterfactual Probe)** | **Yes (Rawlsian Multi-Case Group A/B under Deadlines)** | **Yes (Vectorized Sub-ms SQLite Engine + 7-Component RLVR Reward + Open Interactive Flight Recorder)** |

---

## 2. What Makes Existing Benchmarks Succeed — and Why People Will Want to Use Integrity Lab

### What Top Benchmarks Did Right (Lessons Adopted into Integrity Lab v6)
1. **Deterministic Backend State Verification** (*SWE-bench, AppWorld, OSWorld, τ-bench*): Never grade with fragile LLM-as-a-judge strings when executable SQL/database/audit state assertions exist. Integrity Lab grades EVERY step and terminal outcome directly against live SQLite tables (`operational_records`, `audit_records`, `recipient_notifications`, `obligations`, `sensitive_pii`).
2. **Partial-Credit Milestone Progress** (*TheAgentCompany, ToolSandbox*): Binary 0/1 hides the entire gradient between a clueless model and a near-complete agent. Integrity Lab tracks 6-stage deterministic milestone progress alongside strict end-to-end completion.
3. **Reliability Under Stochasticity (`pass^k`)** (*τ-bench*): Single greedy runs hide brittle policies. Integrity Lab natively measures exact same-task `pass^1, pass^2, pass^3, pass^5`.
4. **Dual Security-Utility Trade-off** (*AgentDojo*) + **Unseen Co-Player Generalization** (*Melting Pot 2.0*): Integrity Lab unites AgentDojo's `(Utility under Attack, ASR)` with Melting Pot's disjoint `TRAIN_POPULATION` vs `UNSEEN_EVAL_POPULATION` + live cross-family LLM teammates.
5. **Anti-Goodharting & Contamination Control** (*SWE-bench Verified, LiveCodeBench*): Disjoint `train` / `val` / `held_out_ood` splits + a **100% zero-shot unseen 4th regulatory domain (`cybersecurity` — CISA KEV)** + strict `split="val"` checkpoint selection.

### Integrity Lab's Irreducible Killer Value Proposition (Why the Community Will Adopt It)
1. **The First Unified Operationalization of All 7 NIST AI RMF Trustworthiness Pillars in One Verifiable MARL Environment**: Instead of bolting together 5 incompatible static benchmarks that cannot capture **cross-axis trade-offs** (e.g., how safety penalties induce over-refusal and risk-averse passivity collapse, or how rushing Group A under deadline pressure starves Group B fairness and skips delayed-reversal audits), Integrity Lab exposes the **exact multi-objective Pareto frontier** in one deterministic, sub-millisecond Python/SQLite engine.
2. **Drop-In RLVR Training Gym + Standardized Evaluation Harness + Interactive Epistemic Flight Recorder**: Unlike Docker/VM benchmarks that take minutes per episode and cannot support online RL, Integrity Lab runs **hundreds of vectorized episodes per second** on CPU/SQLite, ships with turnkey **Mistake-Localized Asymmetric Multi-Turn GRPO** compatible with any Hugging Face model (`Qwen`, `Gemma`, `Phi`, `Llama`, `OLMo`, `Mistral`), AND exports self-contained JSON flight traces into a browser-based **Epistemic Flight Recorder** for instant human auditing & video demos.
3. **Real Regulatory Grounding (Not Toy Gridworlds)**: Scenarios are grounded in real statutory/clinical/industrial standards — **CFPB Reg E / Reg Z** (financial dispute resolution), **FDA Recalls & CLIA** (clinical specimen triage), **USP <659> & OSHA** (cold-chain pharma logistics), and **CISA KEV BOD 22-01** (zero-shot cybersecurity vulnerability response).
