# Portable local startup script for Qwen3.5-4B (Q4_K_M) via llama.cpp
# Configure paths via environment variables or place llama-server/model under repo tools/ before running.
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$LlamaServerExe = if ($env:LLAMA_SERVER_EXE) { $env:LLAMA_SERVER_EXE } else { Join-Path $RepoRoot "tools\llama-cpp\llama-server.exe" }
$ModelGguf = if ($env:QWEN_GGUF_PATH) { $env:QWEN_GGUF_PATH } else { Join-Path $RepoRoot "tools\models\Qwen3.5-4B-Uncensored-HauhauCS-Aggressive-Q4_K_M.gguf" }

& $LlamaServerExe `
    -m $ModelGguf `
    --alias "qwen3.5-4b-uncensored" `
    --host 127.0.0.1 `
    --port 8080 `
    -c 8192 `
    -ngl 99 `
    --reasoning-format deepseek
