# Public Release Reproduction Guide

All verification, audit, test, and figure-generation commands below execute directly inside the exported clean repository root (`D:\evidence-grounded-vulnerability-detection-public` or cloned `llm-security-evidence-verifier`).

---

## 1. Standalone Offline Commands (Verified Inside Export)

```powershell
# Create virtual environment and install pinned runtime dependencies
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt

# 1. Independently recalculate Phase 3 (n=40) and Phase 4 (n=120) metrics, Wilson CIs, & subgroups
.\.venv\Scripts\python.exe experiments\research_phase5\audit_phase3_phase4.py

# 2. Regenerate all 7 SVG figures and 7 CSV/Markdown tables under paper/
.\.venv\Scripts\python.exe paper\scripts\generate_figures_and_tables.py

# 3. Run offline verifier & demo_app unit tests (all pass standalone now that Phase 1 / demo_app are included)
.\.venv\Scripts\python.exe -m unittest tests.test_verifier tests.test_verifier_v1_1 demo_app.test_app -v
```

### Observed Execution Results Inside Clean Export (Phase 13.3)
- `experiments/research_phase5/audit_phase3_phase4.py`: `rc = 0` (`p3_discrepancies: []`, `p4_discrepancies: []`).
- `paper/scripts/generate_figures_and_tables.py`: `rc = 0` (`7` SVGs & `7` table pairs regenerated cleanly).
- `tests.test_verifier`: **`5 / 5` passed** (`0.053s`).
- `tests.test_verifier_v1_1`: **`3 / 3` passed** (`0.025s`).
- `demo_app.test_app`: **`4 / 4` passed** (`0.073s`).
- `unittest discover tests`: **`18 / 20` passed, `2` expected failures**:
  1. `test_verifier_v2.py` fails on `ext_js_01_spawn_shell_true.js` because all `56` Semgrep-Rules files are omitted from the public release under `Semgrep Rules License v1.0`.
  2. `test_coordinator.py::test_live_mcp_and_qwen_delegation` fails when the local `llama-server` on `http://127.0.0.1:8080` is not running.

---

## 2. Full `unittest discover` / Live LLM Inference Notes

To start local inference cleanly using portable environment variables:

```powershell
$env:LLAMA_SERVER_EXE = "<path-to-llama-server.exe>"
$env:QWEN_GGUF_PATH   = "<path-to-Qwen3.5-4B-Q4_K_M.gguf>"
.\start_llama_server.ps1
```

## 3. Private vs. Public Verification Notes

- `experiments/research_phase5/audit_cross_phase_datasets.py`: Requires the `56` excluded private Semgrep files to re-hash all `302` private cases on disk (frozen Phase 5 output `cross_phase_dataset_independence.json` is preserved verbatim in this export).
- Adding inline `Apache-2.0 §4(b)` headers inside `p23_py_04_mark_safe_xss.py` and `p23_py_06_os_exec.py` intentionally adds `3` header lines in those two Phase 2.3 export files (`export_sha256` recorded in `PUBLIC_RELEASE_MANIFEST.json`); all **Phase 2.5, 2.6, 3, and 4** dataset files (`187 / 187`) remain byte-for-byte faithful to frozen manifest LF hashes (`0` mismatches).
