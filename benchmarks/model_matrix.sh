#!/usr/bin/env bash
# The same judge cases through six configurations. Rows go to benchmarks/results/judge_eval.jsonl with a `config` label;
# benchmarks/run.py tabulates them. The NVIDIA key is read from NVIDIA_API_KEY (or NGJ_LLM_API_KEY) in the environment
# and is never echoed. A configuration whose model does not answer fails; nothing is swapped in for it.
#
#   NVIDIA_API_KEY=... benchmarks/model_matrix.sh                 # all sixteen cases, hosted arms
#   benchmarks/model_matrix.sh qwen J1-a-clear J2-b-clear         # one arm, chosen cases
set -u
cd "$(dirname "$0")/.."
SUPER=nvidia/nemotron-3.5-super-vl-120b-a12b
LIGHT=nvidia/nemotron-3.5-lightning-30b-a3b
ARMS="lightning super hybrid rag full deep"            # qwen (local, ~15 min a case on CPU) only when asked for
case "${1:-}" in qwen|lightning|super|hybrid|rag|full|deep) ARMS=$1; shift;; esac
CASES=${*:-$(ls benchmarks/judge_cases | sed 's/\.json$//' | sort -V)}
export NGJ_MALWARE_SCAN=false
for arm in $ARMS; do
  mode=express; unset NGJ_LLM_DEEP_AGENTS
  case $arm in
    qwen)      export NGJ_LLM_PROVIDER=ollama NGJ_LLM_MODEL=ngj-qwen3.5-4b-16k:latest NGJ_LLM_MODEL_FAST=;;   # offline fallback
    lightning) export NGJ_LLM_PROVIDER=nvidia NGJ_LLM_MODEL=$LIGHT NGJ_LLM_MODEL_FAST=$LIGHT;;
    super)     export NGJ_LLM_PROVIDER=nvidia NGJ_LLM_MODEL=$SUPER NGJ_LLM_MODEL_FAST=$SUPER;;
    hybrid)    export NGJ_LLM_PROVIDER=nvidia NGJ_LLM_MODEL=$SUPER NGJ_LLM_MODEL_FAST=$LIGHT;;
    rag)       export NGJ_LLM_PROVIDER=nvidia NGJ_LLM_MODEL=$SUPER NGJ_LLM_MODEL_FAST=$SUPER; mode=baseline;;      # one model with retrieval
    full)      export NGJ_LLM_PROVIDER=nvidia NGJ_LLM_MODEL=$SUPER NGJ_LLM_MODEL_FAST=$LIGHT; mode=comprehensive;; # full adversarial
    deep)      export NGJ_LLM_PROVIDER=nvidia NGJ_LLM_MODEL=$SUPER NGJ_LLM_MODEL_FAST=$LIGHT NGJ_LLM_DEEP_AGENTS=NeutralJudge,ReviewJudge;;  # hybrid, the judge reasons first
  esac
  echo "== $arm ($mode) $(date -u +%H:%M)"
  # shellcheck disable=SC2086
  NGJ_EVAL_CONFIG=$arm NGJ_DATABASE_URL=sqlite:///./var/matrix-$arm.db uv run python benchmarks/judge_eval.py $mode $CASES
done
