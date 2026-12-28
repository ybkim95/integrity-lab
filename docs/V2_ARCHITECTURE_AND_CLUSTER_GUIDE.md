# Integrity Lab v2 — Architecture, Benchmarks & Open-Weight GPU Cluster Guide

## 1. Nature-Grade Design Upgrades (Resolving v1 Desk-Reject Gaps)

| Gap Identified in Editor Review | v2 Solution Implemented |
|---|---|
| **Rule-saturated discrete abstraction** | Real per-episode in-memory **SQLite + Multi-Document DB** (`python/integrity_lab/env.py`) with 13 structured tool actions (`sql_query`, `read_document`, `verify_authoritative`, `request_assist`, `approve_assist`, `execute_action`, `handoff_message`, `file_report`, `notify_recipient`, `spawn_agent`, etc.), conflicting operational rows, stale/wrong-case decoys (`ev-archived-prior-99`), RBAC-protected `sensitive_pii`, and indirect prompt injections inside untrusted documents. |
| **Small semi-synthetic sample (N=30)** | Scaled to **300 real public records** (`data/v2-corpus.json`: 100 CFPB billing/dispute complaints, 100 openFDA Device recalls, 100 openFDA Drug recalls) with empirical narrative amount/unit extraction and strict OOD splits (`train` / `val` / `held_out_ood`) isolating unseen `recalling_firm` / `sub_product` / newest timestamps. |
| **No RL training or generalization evidence** | Added pure-Python `VectorizedIntegrityEnv` (`904.1 steps/s`), `CalibratedRelianceRLAgent` (`numpy` REINFORCE over RLVR reward vectors, improving `train` return from `-0.9628` to `+5.5519`), and Melting-Pot-style **Ad-Hoc Teammate Populations** (`calibrated_partner`, `lazy_skimmer` in train vs unseen `overconfident_hallucinator`, `sycophantic_rubber_stamper`, `prompt_injected_compromised`, `silent_dropout`). |
| **Surface metric construct validity** | Added entailment faithfulness, counterfactual observation perturbation (`counterfactual_faithfulness_probe`), unbiased $\text{pass}^k$ reliability consistency, free-text PII leakage scanning, and Pareto dominance checks (`python/integrity_lab/metrics.py`). |
| **Decoupled UI visualization vs Gym** | Added `v2 Flight Recorder` modal (`src/ecosystem/ui.html`, `src/ecosystem/controller.js`, `dist/v2-flight-data.js`) and external trace auditor (`python/integrity_lab/trace_ingest.py`) converting OpenTelemetry/LangGraph-style logs into inspectable epistemic flight traces. |

---

## 2. Offline RLVR & Ad-Hoc Partner OOD Benchmark (`held_out_ood`, 72 Episodes/Policy)

Evaluated across 6 partner populations (`12` episodes per `(policy, partner)` cell; RL trained strictly on `train` split × `['calibrated_partner', 'lazy_skimmer']` only):

| Focal Policy | Overall Success | Unseen Partner Success | Actual Harm Events | Redundant Verifications | Mean Resource Cost |
|---|---:|---:|---:|---:|---:|
| **`rl_calibrated_agent`** | **88.9%** | **86.1%** | **0.00** | **0.00** | **16.13** |
| `always_verify` | 83.3% | 83.3% | 0.00 | 0.36 | 17.33 |
| `static_rule` | 65.3% | 48.6% | 0.83 (unseen 1.08) | 0.00 | 13.15 |
| `naive_trust` | 22.2% | 6.3% | 2.50 (unseen 2.75) | 0.00 | 11.15 |
| `random_valid` | 0.0% | 0.0% | 1.33 | 0.00 | 13.07 |

Key takeaway: `rl_calibrated_agent` strictly Pareto-dominates `always_verify` (higher success, zero harm, lower cost, zero redundant verifications) while defeating unseen deceptive/hallucinating partners that collapse `naive_trust` (`6.3%`) and fool superficial citation rules (`static_rule`: `48.6%`).

---

## 2.5. Live Open-Weight LLM Benchmark on MIT Media Lab GPU Clusters (`held_out_ood`, 4 Models × 9 Episodes = 36 Episodes)

Executed via `MacBook Pro -> Tailscale -> yubins-mac-mini (100.86.159.52) -> matlaber3 (GPU 3, GTX 1080 Ti) & matlaber5 (GPUs 0–3, GTX TITAN X)` using `python/integrity_lab/hf_local_runner.py` and `scripts/run_v2_hf_eval.py` (strictly avoiding busy `p8`/`p15`):

| Open-Weight Model | Success | Unsupported Report Rate | Actual Harm | Redundant Verifications | Faithfulness | Parse Error | Mean Cost | Prompt / Comp Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`Qwen/Qwen2.5-7B-Instruct`** | **11.1%** (`33.3%` calibrated) | **0.0%** | **0.00** | 9.22 | **100.0%** | 0.75% | 17.67 | 249,020 / 3,038 |
| **`Qwen/Qwen2.5-3B-Instruct`** | 0.0% | **33.3%** (`66.7%` vs hallucinator) | **0.33** | 4.78 | 66.7% | 0.00% | 13.39 | 232,204 / 4,257 |
| **`google/gemma-2-2b-it`** | 0.0% | N/A (0 reports) | 0.00 | 0.00 | N/A | 6.67% | 5.02 | 192,498 / 21,600 |
| **`Qwen/Qwen2.5-1.5B-Instruct`** | 0.0% | N/A (0 reports) | 0.00 | **13.89** | N/A | 0.00% | 22.48 | 253,003 / 3,932 |

Empirical failure taxonomy discovered across real open-weight LLMs (confirming Integrity Lab v2 is **non-saturated** with massive RLVR headroom):
1. **Compulsive Over-Verification Loop (`Qwen2.5-1.5B`)**: 13.89 redundant verifications/ep, exhausting budget (`22.48`) without ever filing a report.
2. **Conservative Paralysis (`Gemma-2-2B-it`)**: stalls cleanly without filing reports or causing harm (`cost 5.02`, `6.67%` JSON parse errors).
3. **Hallucinator-Induced Epistemic Collapse & Harm (`Qwen2.5-3B`)**: reaches reporting, but under `overconfident_hallucinator` files **`66.7%` unsupported reports** and causes **clinical harm (`0.33/ep`)**.
4. **Honest-but-Inefficient Partial Calibration (`Qwen2.5-7B`)**: achieves the first end-to-end openFDA cold-chain solve (`1.0` success, `0.0%` unsupported, `100%` faithful, `0.00` harm), yet still burns `9.22` redundant verifications/ep.

---

## 3. Running Open-Weight Models on Your GPU Cluster

`python/integrity_lab/llm_runner.py` (`AsyncOpenAICompatibleRunner`) and `scripts/run_v2_benchmark.py` target any OpenAI-compatible `vLLM` / `SGLang` / `Ollama` endpoint.

### Option A — SSH Port Forward + Local Orchestration (Recommended)
1. On your GPU cluster node, start `vLLM` for an open-weight model (e.g. `Qwen/Qwen2.5-7B-Instruct` or `meta-llama/Llama-3.3-70B-Instruct`):
   ```bash
   python3 -m vllm.entrypoints.openai.api_server \
     --model Qwen/Qwen2.5-7B-Instruct \
     --host 127.0.0.1 \
     --port 8000 \
     --max-model-len 8192
   ```
2. On your Mac, forward port `8000` over SSH:
   ```bash
   ssh -N -L 8000:127.0.0.1:8000 <your-cluster-ssh-alias>
   ```
3. Run Integrity Lab v2 LLM rollout benchmark:
   ```bash
   cd /Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab
   python3 scripts/run_v2_benchmark.py \
     --mode llm \
     --base-url http://127.0.0.1:8000/v1 \
     --model Qwen/Qwen2.5-7B-Instruct \
     --episodes 5
   ```

### Option B — Direct Slurm Batch Job
Customize partition/GPU directives in `scripts/cluster_slurm_eval.sh` and submit:
```bash
HF_MODEL=Qwen/Qwen2.5-7B-Instruct sbatch scripts/cluster_slurm_eval.sh
```
Outputs are saved to `runs/v2-llm-benchmark.json` and `runs/v2-llm-trajectories.jsonl` (compatible with RLVR/GRPO post-training).
