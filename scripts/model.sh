#!/usr/bin/env bash
set -euo pipefail
mkdir -p .cache
cd .cache
fetch() {
  if ! echo "$1  $2" | sha256sum --status -c - 2>/dev/null; then
    curl -fsSL --max-time 180 --retry 1 "$3" -o "$2"
    echo "$1  $2" | sha256sum -c -
  fi
}
fetch 1d016eb3f2836426cbc9460136f80ae291d3780bd240757db7f193b89773ed47 llama.tar.gz https://github.com/ggml-org/llama.cpp/releases/download/b13681/llama-b13681-bin-ubuntu-x64.tar.gz
fetch b139949c5bd74937ad8ed8c8cf3d9ffb1e99c866c823204dc42c0d91fa181897 qwen.gguf https://huggingface.co/unsloth/Qwen3-1.7B-GGUF/resolve/d7f544eead698dbd1f15126ef60b45a1e1933222/Qwen3-1.7B-Q4_K_M.gguf
mkdir -p llama
tar -xzf llama.tar.gz --strip-components=1 -C llama
