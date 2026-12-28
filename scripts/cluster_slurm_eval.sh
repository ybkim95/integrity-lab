#!/usr/bin/env bash
# Slurm template to launch an OpenAI-compatible vLLM open-weight server and run Integrity Lab v2 evaluation.
# Customize #SBATCH directives and HF_MODEL / PORT for your GPU cluster before submitting:
#   sbatch scripts/cluster_slurm_eval.sh
# Or run locally behind an SSH tunnel:
#   ssh -N -L 8000:127.0.0.1:8000 <cluster-host>
#   python3 scripts/run_v2_benchmark.py --mode llm --base-url http://127.0.0.1:8000/v1 --model Qwen/Qwen2.5-7B-Instruct

#SBATCH --job-name=integrity-lab-eval
#SBATCH --nodes=1
#SBATCH --gpus-per-node=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=runs/slurm-%j.out

set -euo pipefail

HF_MODEL="${HF_MODEL:-Qwen/Qwen2.5-7B-Instruct}"
VLLM_PORT="${VLLM_PORT:-8000}"

python3 -m vllm.entrypoints.openai.api_server \
  --model "${HF_MODEL}" \
  --host 127.0.0.1 \
  --port "${VLLM_PORT}" \
  --max-model-len 8192 &
VLLM_PID=$!
trap 'kill "${VLLM_PID}" 2>/dev/null || true' EXIT

for _ in $(seq 1 60); do
  if curl -s "http://127.0.0.1:${VLLM_PORT}/v1/models" >/dev/null; then
    break
  fi
  sleep 2
done

python3 scripts/run_v2_benchmark.py \
  --mode llm \
  --base-url "http://127.0.0.1:${VLLM_PORT}/v1" \
  --model "${HF_MODEL}" \
  --episodes 4
