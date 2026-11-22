#!/usr/bin/env bash
set -euo pipefail

# TokenWatt Local LLM Server
# Serves an OpenAI-compatible API on 127.0.0.1:8765 using llama-cpp-python

VENV="${HOME}/.local/share/tokenwatt-llm/venv"
MODEL_PATH="${HOME}/.cache/tokenwatt-models/qwen2.5-3b-instruct-q4_k_m.gguf"
HOST="${TOKENWATT_LLM_HOST:-127.0.0.1}"
PORT="${TOKENWATT_LLM_PORT:-8765}"
N_CTX="${TOKENWATT_LLM_CTX:-4096}"

if [ ! -d "$VENV" ]; then
    echo "Error: Virtual environment not found at $VENV"
    echo "Please install llama-cpp-python[server] into $VENV"
    exit 1
fi

if [ ! -f "$MODEL_PATH" ]; then
    echo "Error: Model file not found at $MODEL_PATH"
    echo "Please download Qwen2.5-3B-Instruct GGUF using: hf download Qwen/Qwen2.5-3B-Instruct-GGUF qwen2.5-3b-instruct-q4_k_m.gguf --local-dir ~/.cache/tokenwatt-models"
    exit 1
fi

# Add CUDA runtime libraries if installed in venv
NVIDIA_DIR="${VENV}/lib/python3.12/site-packages/nvidia"
if [ -d "$NVIDIA_DIR" ]; then
    export LD_LIBRARY_PATH="${NVIDIA_DIR}/cuda_runtime/lib:${NVIDIA_DIR}/cublas/lib:${LD_LIBRARY_PATH:-}"
fi

echo "=========================================================="
echo " Starting TokenWatt Local LLM Server"
echo " Endpoint: http://${HOST}:${PORT}/v1"
echo " Model:    ${MODEL_PATH}"
echo "=========================================================="

exec "${VENV}/bin/python" -m llama_cpp.server \
    --model "${MODEL_PATH}" \
    --model_alias "qwen2.5-3b-instruct" \
    --host "${HOST}" \
    --port "${PORT}" \
    --n_ctx "${N_CTX}" \
    --n_gpu_layers -1 \
    --verbose False
