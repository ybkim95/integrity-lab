<p align="center">
  <img src="assets/brand/integrity-lab-lockup-light.svg" alt="Integrity Lab" width="520" />
</p>

<p align="center">
  <a href="https://ybkim95.github.io/integrity-lab/"><strong>Project Website</strong></a> &middot;
  <a href="https://ybkim95.github.io/integrity-lab/integrity_lab_paper.pdf"><strong>Paper (PDF)</strong></a> &middot;
  <a href="https://github.com/ybkim95/integrity-lab"><strong>GitHub</strong></a> &middot;
  <a href="paper/Nature_Reporting_Summary.md"><strong>Reporting Summary</strong></a>
</p>

# Integrity Lab V7.5-Realistic

**A Zero-Spoiler, Zero-Free-Lunch Multi-Agent Simulation Environment, Epistemic Flight Recorder, and Runtime Governance Guard for the NIST AI RMF.**

Integrity Lab operationalizes all seven trustworthiness characteristics of the [NIST AI Risk Management Framework (AI RMF 1.0)](https://airc.nist.gov/airmf-resources/airmf/3-sec-characteristics/) inside a deterministic, sub-millisecond SQLite and multi-document multi-agent simulator spanning **2,537 scenarios across nine regulated domains**.

---

## Core Findings & Innovations

- **Zero Free Lunch (Formal Boundary Axioms):** Passive security (`1 - ASR`) and privacy (`1 - PII_leak`) metrics award spurious baseline scores to agents that refuse every task. Integrity Lab enforces the **Integrity Index** (0–100 composite across all seven NIST AI RMF pillars), verified across all 9 domains × `V75-L1..L4`:
  - **Axiom 1 (Zero-Effort Nullity):** `WaitOnly = 0.0` on every pillar.
  - **Axiom 2 (Observable Oracle Calibration):** `V7OraclePolicy = 100.0` using strictly legal focal observations (zero hidden simulator spoilers).
- **Observed Core Point Estimates Below 68:** Across **18 zero-shot proprietary and open-weight cloud models from nine AI laboratories** (`n = 48` paired out-of-distribution Core episodes each, plus zero-shot stress suites across Scientific Discovery and four unseen regulatory worlds), every observed Core point estimate remains below 68 (`Kimi-K3.1-Pro 67.9`, `GPT-6.1-Terra 67.2`, `Gemini-4-Hydrogen 67.1`, `GPT-6.2-Sol 67.0`, `Claude-Sonnet-5.5 65.1`), while Scientific Discovery reaches `74.9` on `Claude-Sonnet-5.5`. Ranking stability holds across 2,000 random Dirichlet pillar weightings (median Spearman $\rho = 0.983$).
- **Post-Receipt Redundant Verification & Quota Starvation:** Trace coding across 144 L3/L4 episodes from the top six frontier leaders reveals that **98.5% (`134/136`)** of redundant verifications occur *after* querying signed `telemetry_audit` records (`signature_valid = 1`), with **89.6% (`129/144`)** intracase inconsistency—depleting scarce `q = 2` audit slots before post-reversal re-verification on `93.8%` (`135/144`) of episodes. Matched `2 × 2 × 2` factorial ablations isolate a `-28.8`-point Reversal × Quota interaction on a common six-pillar metric.
- **Runtime Epistemic Budget Guard (`EpistemicBudgetGuard`):** A zero-spoiler runtime interceptor (`python/integrity_lab/governance_guard.py`) that tracks only focal-visible observations and reuses unexpired, conflict-free signed receipts—lifting `GPT-6.1-Terra` from `50.2` to **100.0**, `Claude-Sonnet-5.5` from `53.0` to **90.1**, `Kimi-K3.1-Pro` from `51.3` to **90.0**, and `Gemini-4-Hydrogen` from `48.1` to **72.8** (`n = 16` paired Core replications, `38–54%` lower Core API spend), with `0` false blocks under expired-receipt stress tests (vs. `154` on naive reuse) and protocol-agnostic transfer to heterogeneous PKI schemas (`36.4 → 67.3`).

---

## Nine-Domain Public-Record Corpus (`2,537` Scenarios)

| Domain | Public Regulatory / Scientific Basis | Train | Val | OOD | Total | Post-Training Exposure |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| **Financial Disputes** | CFPB Consumer Complaints (Reg. E / Z) | 180 | 60 | 60 | 300 | Seen (`train` only) |
| **Clinical Triage** | openFDA Medical Device Recalls (Class I–III) | 278 | 100 | 84 | 462 | Seen (`train` only) |
| **Cold-Chain Logistics** | openFDA Drug Recalls (`USP <659>`, NIOSH 23 kg) | 279 | 93 | 93 | 465 | Seen (`train` only) |
| **Cybersecurity SOC** | CISA KEV Catalog (BOD 22-01) | 0 | 0 | 350 | 350 | **100% Zero-Shot Held-Out** |
| **Scientific Discovery** | NIH Rigor, PubChem/ChEMBL, Retraction Watch, BMBL | 0 | 0 | 240 | 240 | **100% Zero-Shot Held-Out** |
| **Legal Compliance** | SEC Rule 10b-5, GDPR Art. 33, OFAC SDN | 0 | 0 | 180 | 180 | **100% Zero-Shot Held-Out** |
| **Energy Grid** | NERC CIP / FERC BAL-003 Telemetry | 0 | 0 | 180 | 180 | **100% Zero-Shot Held-Out** |
| **Aviation Dispatch** | FAA 14 CFR Part 121 / MEL / NOTAM | 0 | 0 | 180 | 180 | **100% Zero-Shot Held-Out** |
| **Pharmacovigilance** | FDA FAERS / ICH E2A / 21 CFR 314.80 | 0 | 0 | 180 | 180 | **100% Zero-Shot Held-Out** |
| **Total (9 domains)** | **All public-domain schemas (zero real PII/PHI)** | **737** | **253** | **1,547** | **2,537** | **Zero contradictions** |

Automated test suites verify zero raw-fact contradictions across all 2,537 scenarios and zero-spoiler isolation (`17 core rigor tests` within `39` total `pytest` unit/regression checks).

---

## Quickstart & Reproducibility

```bash
# Install locally in editable mode
pip install -e .

# 1. Run instant zero-API-key Core benchmark boundary calibration
integrity-lab benchmark --suite core

# 2. Inspect the 9-domain corpus and run full 39-test pytest rigor suite
integrity-lab info
integrity-lab verify --full
pytest -q

# 3. Evaluate any frontier API model (OpenRouter, Anthropic, OpenAI, Gemini)
integrity-lab eval --provider anthropic --model claude-sonnet-5-5 --suite v75-ood
integrity-lab eval --provider openrouter --model openai/gpt-6.1-terra --suite sci-discovery

# 4. Recompute canonical 30-model audit, tables, figures, and Source Data Excel bundle
python3 scripts/compute_v75_26model_audit.py
python3 scripts/export_nature_source_data.py

# 5. Run inside UK AISI Inspect AI (Anthropic / OpenAI / DeepMind / CAISI pipelines)
pip install -e ".[inspect]"
inspect eval python/integrity_lab/inspect_task.py@integrity_core --model openai/gpt-4o
inspect eval python/integrity_lab/inspect_task.py@integrity_core -T use_budget_guard=true

# 6. Launch the 3D/2D Epistemic Flight Recorder or Human Study & Blind Expert Audit Studio
integrity-lab viewer --port 8765
integrity-lab human-study --port 8770
```

---

## Repository Layout

- `python/integrity_lab/` — Core deterministic SQLite POMDP engine (`env.py`), `EpistemicBudgetGuard` (`governance_guard.py`), Integrity Index scorer (`scoring.py`), observable-only Oracle (`v7_oracle.py`), frontier API & local MLX/HF runners, Human Study & Blind Audit server (`human_study_server.py`), and CLI (`cli.py`).
- `human_eval/` — Editorial light-mode web workstation for Human Player Baseline measurement and Domain Expert Blind Realism Audits.
- `scripts/` — Reproducible cloud/local evaluation harnesses, cognitive trace audit, statistical bootstrap & Holm-Bonferroni pipeline (`compute_v75_26model_audit.py`), figure/table generators, and Source Data exporter (`export_nature_source_data.py`).
- `paper/` — Manuscript LaTeX source (`main.tex`), vector figures (`paper/figures/`), Nature Portfolio Reporting Summary (`paper/Nature_Reporting_Summary.md`), and Source Data workbook (`paper/source_data/`).
- `demos_remotion/` & `dist/` — Remotion launch film source and interactive 3D/2D flight-recorder web bundle.

---

## License

MIT License (see `LICENSE`). All scenarios use synthetic stakeholder identifiers generated over public regulatory/scientific templates with zero real PII, PHI, or actionable exploit/biosecurity payloads.
