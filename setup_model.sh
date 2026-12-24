#!/usr/bin/env bash
# Pinned public artifacts, no account, payments, or credentials required.
set -euo pipefail
base="$(cd "$(dirname "$0")" && pwd)"
dir="${REPLICATEGUARD_MODEL_DIR:-$base/../sentry-preflight}"
mkdir -p "$dir"; cd "$dir"
fetch() {
  local url="$1" file="$2" sha="$3" cap="$4"
  if [[ -f "$file" ]] && printf '%s  %s\n' "$sha" "$file" | sha256sum -c --status; then
    echo "Verified existing $file"
  else
    curl --fail --location --retry 1 --connect-timeout 15 --max-time 300 --max-filesize "$cap" --output "$file.part" "$url"
    printf '%s  %s\n' "$sha" "$file.part" | sha256sum -c
    mv "$file.part" "$file"
  fi
}
fetch https://github.com/ggml-org/llama.cpp/releases/download/b13700/llama-b13700-bin-ubuntu-x64.tar.gz llama.tar.gz fbc3ed5fdf0f7711aeb2b8efbc4fe08faa739e2bf02c063515bae3f80c86b49b 30000000
tar xzf llama.tar.gz
fetch 'https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf?download=true' qwen2.5-0.5b-instruct-q4_k_m.gguf 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db 500000000
echo "Model ready at $dir (linux x86_64, CPU)."
