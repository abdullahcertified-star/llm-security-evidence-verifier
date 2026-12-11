# Reproducibility script for Research Phase 1 (Portable Release Copy)
# Note: Phase 1 source fixtures (demo_app/ and experiments/research_phase1/dataset/) are withheld pending author license confirmation.
$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$HealthUrl = if ($env:LLAMA_HEALTH_URL) { $env:LLAMA_HEALTH_URL } else { "http://127.0.0.1:8080/health" }

try {
    $h = Invoke-RestMethod -Uri $HealthUrl -TimeoutSec 3
    if ($h.status -ne "ok") { throw "llama-server health not ok" }
} catch {
    Write-Error "llama-server is not running on $HealthUrl. Start it first with: $(Join-Path $RepoRoot 'start_llama_server.ps1')"
}

& $VenvPython (Join-Path $RepoRoot "experiments\research_phase1\build_dataset.py")
& $VenvPython -m unittest tests.test_verifier -v
& $VenvPython (Join-Path $RepoRoot "experiments\research_phase1\run_experiments.py")
