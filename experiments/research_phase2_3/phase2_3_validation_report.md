# Phase 2.3 — Verifier v2.1 Development and Independent Validation Report

## 1. Preservation of Previous Experiments

All prior experimental artifacts remain untouched and immutable:
- Phase 1 (`experiments/research_phase1/`, `coordinator/verifier.py`)
- Phase 1.1 (`coordinator/verifier_v1_1.py`)
- Phase 2 (`experiments/research_phase2_external/`)
- Phase 2.1 & Phase 2.2 (`coordinator/verifier_v2/`, `experiments/research_phase2_1/`)

All Phase 2.3 work was isolated to `coordinator/verifier_v2_1/` and `experiments/research_phase2_3/`.

---

## 2. Verifier v2.1 Implementation Summary

`LanguageAwareVerifierV2_1` (`coordinator/verifier_v2_1/`) addresses the documented Phase 2.2 P0 and P1 gaps using AST-based analysis while preserving safe-guard recognition:

- **P0 — JavaScript `sql_injection` Support (`js_engine.py`):** Added `sql_injection` to `JavaScriptVerificationEngineV2_1.SUPPORTED_CATEGORIES`; added ESTree tracking of dynamic SQL expressions (`+`, `+=`, non-constant template literals, `.concat(...)`) flowing into `.query()` / `.execute()`, while preserving safe-guards on parameterized/constant queries. Added fallback parsing for snippets using `await` inside non-`async` functions.
- **P0 — `spawn()` & Process-Execution Sinks (`js_engine.py`):** Detects `spawn` / `spawnSync` / `execFile` with `{ shell: true }`, shell binaries (`sh`, `bash`, `cmd`, `powershell`, `pwsh`) with non-literal arguments, or non-literal command executables, while guarding `{ shell: false }` and all-literal invocations.
- **P0 — JavaScript Path Traversal (`js_engine.py`):** Tracks dynamic `path.resolve` / `path.join` / `pth.resolve` / `pth.join` variables flowing into file I/O sinks (`fs.*`, `writeFileTo`, `sendFile`, `download`), while preserving `.startsWith(...)` and unconditional `path.basename(...)` guards.
- **P1 — Insecure WebSocket `ws://` (`js_engine.py`):** Tracks `ws://` scheme literals and constructed URI variables passed to `new WebSocket(...)` / `WebSocket(...)`, while guarding `wss://`.
- **P1 — Python AST Refinements (`python_engine.py`) & Prompt Taxonomy (`router.py`):** Added chained ORM call resolution (`.extra(...)`), per-alias `xml.*` vs `defusedxml` tracking, `file://` SSRF detection in `urlopen`/`urlretrieve`, `usedforsecurity=False` guard for `hashlib`, and `TAXONOMY_GUIDANCE_V2_1` in prompts to reduce `cryptographic_weakness`, `xml_vulnerability`, `redos`, and `insecure_deserialization` mislabeling.

---

## 3. Regression Test Results (`24/24` Passed)

Executed via `.\.venv\Scripts\python.exe experiments\research_phase2_3\test_verifier_v2_1_regression.py` (persisted in `regression_test_results.json`):

| Test ID | Group | File | Category | Expected | Actual | Pass |
|---|---|---|---|---|---|---|
| `reg_pure_js_01` | `pure_verifier_failure` | `p21_js_01_dangerous_spawn_shell.js` | `command_injection` | `confirmed` | `confirmed` (line 6) | PASS |
| `reg_pure_js_02` | `pure_verifier_failure` | `p21_js_02_path_traversal_real1.js` | `path_traversal` | `confirmed` | `confirmed` (line 28) | PASS |
| `reg_mixed_js_05` | `mixed_failure` | `p21_js_05_insecure_websocket.js` | `insecure_config` | `confirmed` | `confirmed` (line 3) | PASS |
| `reg_mixed_js_08` | `mixed_failure` | `p21_js_08_postgres_sqli.js` | `sql_injection` | `confirmed` | `confirmed` (line 6) | PASS |
| `reg_miss_py_01` | `p21_missed_vuln` | `p21_py_01_sql_multiline.py` | `sql_injection` | `confirmed` | `confirmed` (line 30) | PASS |
| `reg_miss_py_02` | `p21_missed_vuln` | `p21_py_02_django_sqli_extra.py` | `sql_injection` | `confirmed` | `confirmed` (line 3) | PASS |
| `reg_miss_py_05` | `p21_missed_vuln` | `p21_py_05_dill_deser.py` | `insecure_deserialization` | `confirmed` | `confirmed` (line 6) | PASS |
| `reg_miss_py_06` | `p21_missed_vuln` | `p21_py_06_random_module.py` | `cryptographic_weakness` | `confirmed` | `confirmed` (line 5) | PASS |
| `reg_miss_py_07` | `p21_missed_vuln` | `p21_py_07_xml_etree.py` | `xml_vulnerability` | `confirmed` | `confirmed` (line 7) | PASS |
| `reg_miss_py_08` | `p21_missed_vuln` | `p21_py_08_urlopen_ssrf.py` | `ssrf` | `confirmed` | `confirmed` (line 17) | PASS |
| `reg_miss_js_04` | `p21_missed_vuln` | `p21_js_04_non_literal_regexp.js` | `redos` | `confirmed` | `confirmed` (line 7) | PASS |
| `reg_miss_js_06` | `p21_missed_vuln` | `p21_js_06_pseudorandom_bytes.js` | `cryptographic_weakness` | `confirmed` | `confirmed` (line 3) | PASS |
| `reg_prev_py_03` | `prev_success` | `p21_py_03_os_popen.py` | `command_injection` | `confirmed` | `confirmed` (line 6) | PASS |
| `reg_prev_py_04` | `prev_success` | `p21_py_04_eval.py` | `code_injection` | `confirmed` | `confirmed` (line 5) | PASS |
| `reg_prev_js_03` | `prev_success` | `p21_js_03_prototype_pollution.js` | `prototype_pollution` | `confirmed` | `confirmed` (line 5) | PASS |
| `reg_prev_js_07` | `prev_success` | `p21_js_07_script_tag_xss.js` | `xss` | `confirmed` | `confirmed` (line 66) | PASS |
| `reg_clean_py_01` | `clean_control` | `p21_clean_py_01_mark_safe_secure.py` | `xss` | `not_confirmed` | `inconclusive` | PASS |
| `reg_clean_py_02` | `clean_control` | `p21_clean_py_02_new_candidates_none.py` | `sql_injection` | `not_confirmed` | `inconclusive` | PASS |
| `reg_clean_py_03` | `clean_control` | `p21_clean_py_03_subprocess_ok.py` | `command_injection` | `not_confirmed` | `inconclusive` | PASS |
| `reg_clean_py_04` | `clean_control` | `p21_clean_py_04_hash_ok.py` | `cryptographic_weakness` | `not_confirmed` | `inconclusive` | PASS |
| `reg_clean_js_01` | `clean_control` | `p21_clean_js_01_postgres_sqli_ok.js` | `sql_injection` | `not_confirmed` | `inconclusive` | PASS |
| `reg_clean_js_02` | `clean_control` | `p21_clean_js_02_proto_poll_ok.js` | `prototype_pollution` | `not_confirmed` | `inconclusive` | PASS |
| `reg_clean_js_03` | `clean_control` | `p21_clean_js_03_mysql_sqli_ok.js` | `sql_injection` | `not_confirmed` | `inconclusive` | PASS |
| `reg_clean_js_04` | `clean_control` | `p21_clean_js_04_spawn_shell_ok.js` | `command_injection` | `not_confirmed` | `inconclusive` | PASS |

---

## 4. Fresh Disjoint Held-Out Dataset

Curated and frozen via `curate_phase2_3_dataset.py` into `dataset_manifest.json` **before** running any evaluation:
- **Total Cases:** `24` (`12` Python, `12` JavaScript; `16` vulnerable, `8` clean negative controls).
- **Sources & Licenses:**
  - `PyCQA/bandit` (Apache-2.0, commit `cc4f8e86a50b6c9b7ca45d94125830e2d8432633`)
  - `semgrep/semgrep-rules` (LGPL-2.1, commit `8eb1ac1eaf0926a8b0434a68552f74edcda40db4`)
- **Zero-Overlap Check:** Verified both by filename and SHA-256 content hash against Phase 1 (`eval_cases/`), Phase 2 (`research_phase2_external/`), and Phase 2.1 (`research_phase2_1/`): `zero_overlap_verified: true`.

---

## 5. Held-Out Evaluation Metrics & Statistical Review

Independent recalculation via `audit_phase2_3.py` produced **0 discrepancies** (`discrepancies: []`) between `raw_results.json` and `aggregated_results.json`.

### A. Trial-Level Means & 95% $t$-CIs (`n=3` Trials, `df=2`)

| Configuration | Precision | Recall | F1 | Clean-Case FPR | FNR | Avg Latency (s) | Tokens / Trial |
|---|---|---|---|---|---|---|---|
| `A_qwen_only` | `0.4944` `[0.3903, 0.5986]` | `0.5208` `[0.4312, 0.6105]` | `0.5054` `[0.4823, 0.5285]` | `0.6667` `[0.4874, 0.8460]` | `0.4792` | `41.12` | `20,337.0` |
| `B_conventional_collab` | `0.5048` `[0.2888, 0.7207]` | `0.6250` `[0.4697, 0.7803]` | `0.5579` `[0.3633, 0.7525]` | `0.6667` `[0.4874, 0.8460]` | `0.3750` | `82.12` | `41,106.3` |
| `C_evidence_v1_1` | `0.7111` `[0.2550, 1.0000]` | `0.2292` `[0.0000, 0.4663]` | `0.3452` `[0.0198, 0.6706]` | `0.1667` `[0.0000, 0.3460]` | `0.7708` | `82.19` | `41,106.3` |
| `D_evidence_v2_1` | `0.8301` `[0.7589, 0.9014]` | `0.3125` `[0.1572, 0.4678]` | `0.4524` `[0.2776, 0.6272]` | `0.1250` `[0.1250, 0.1250]` | `0.6875` | `82.15` | `41,106.3` |

### B. Case-Level 95% $t$-CIs (`n=24` / `16` / `8` Independent Files) & Trial Consistency

| Configuration | Per-Case FP (`n=24`) | Per-Case Recall (`n=16`) | Clean-Case Any-FP (`n=8`) | Identical Across All 3 Trials (`n=24`) |
|---|---|---|---|---|
| `A_qwen_only` | `0.3611` `[0.1123, 0.6099]` | `0.5208` `[0.2700, 0.7717]` | `0.6667` `[0.2725, 1.0000]` | `17 / 24` |
| `B_conventional_collab` | `0.4167` `[0.1533, 0.6800]` | `0.6250` `[0.3749, 0.8751]` | `0.6667` `[0.2725, 1.0000]` | `15 / 24` |
| `C_evidence_v1_1` | `0.0556` `[-0.0341, 0.1452]` | `0.2292` `[0.0270, 0.4313]` | `0.1667` `[0.0000, 0.4646]` | `20 / 24` |
| `D_evidence_v2_1` | `0.0417` `[-0.0445, 0.1279]` | `0.3125` `[0.0745, 0.5505]` | `0.1250` `[0.0000, 0.4206]` | `22 / 24` |

### C. Paired Exact Sign Tests (`n=24` Independent Files)

- `D_vs_B_fp_reduction`: `9` wins / `0` losses / `15` ties, `p = 0.003906` (significant).
- `D_vs_A_fp_reduction`: `7` wins / `0` losses / `17` ties, `p = 0.015625` (significant).
- `D_vs_C_fp_reduction`: `1` win / `0` losses / `23` ties, `p = 1.0`.
- `D_vs_B_tp_change`: `0` wins / `5` losses / `19` ties, `p = 0.0625`.
- `D_vs_C_tp_gain`: `2` wins / `1` loss / `21` ties, `p = 1.0`.

### D. Per-Language & Per-Category Results

- **Python (`D_evidence_v2_1`):** Precision `0.7500`, Recall `0.3750`, Clean-Case FPR `0.2500` (vs. `C_evidence_v1_1`: `0.6923` / `0.3750` / `0.3333`).
- **JavaScript (`D_evidence_v2_1`):** Precision `1.0000`, Recall `0.2500`, Clean-Case FPR `0.0000` (vs. `C_evidence_v1_1`: `1.0000` / `0.0833` / `0.0000`).
- **Per-Category Recall (`D_evidence_v2_1`):** `code_injection` (`1.0000`), `insecure_config` (`1.0000`), `redos` (`1.0000`), `insecure_deserialization` (`0.6667`), `ssrf` (`0.3333`), `command_injection` (`0.0000`), `cryptographic_weakness` (`0.0000`), `path_traversal` (`0.0000`), `prototype_pollution` (`0.0000`), `sql_injection` (`0.0000`), `xss` (`0.0000`).

### E. False Positive & False Negative Case Lists (`D_evidence_v2_1`)

- **False Positives (1 case):** `p23_clean_py_03_exec_ok` (clean Python control, `3/3` trials predicted `code_injection`).
- **False Negatives (12 cases):**
  - **7 Model/Partial Failures:** `p23_js_04_proto_poll_loop` (`B=0/3`), `p23_py_02_hashlib_insecure` (`B=0/3`), `p23_py_03_marshal_deser` (`B=2/3, D=2/3`), `p23_py_04_mark_safe_xss` (`B=0/3`), `p23_py_06_os_exec` (`B=0/3`), `p23_py_07_dynamic_urllib` (`B=1/3, D=1/3`), `p23_py_08_system_call` (`B=0/3`).
  - **5 Verifier-Induced JS False Negatives (`B=3/3, D=0/3`):**
    1. `p23_js_03_path_traversal_real2` (`path_traversal`, `inconclusive`)
    2. `p23_js_05_knex_sqli` (`sql_injection`, `inconclusive` — Knex query builder `.raw(...)` not in `.query`/`.execute`)
    3. `p23_js_06_mssql_sqli` (`sql_injection`, `inconclusive` — MSSQL `.request().query(...)` / template patterns)
    4. `p23_js_07_spawn_git_clone` (`command_injection`, `inconclusive` — `spawn('git', ...)` with non-shell binary)
    5. `p23_js_08_insecure_obj_assign` (`prototype_pollution`, `inconclusive` — `Object.assign` pattern not covered by bracket-assignment rule)

---

## 6. Decision Gate

| Criterion | Status | Evidence |
|---|---|---|
| Regression tests pass | **PASS** | `24/24` passed in `test_verifier_v2_1_regression.py`. |
| Dataset provenance & zero-overlap checks pass | **PASS** | `dataset_manifest.json` frozen with commit hashes, licenses, SHA-256 hashes, `0` overlap. |
| Results independently recalculated from raw logs | **PASS** | `audit_phase2_3.py` confirmed `0` discrepancies. |
| Improves recall without destroying FP reduction | **HOLD (Partial)** | `D_evidence_v2_1` improves over `C_evidence_v1_1` (`Recall 0.3125 vs. 0.2292`, `F1 0.4524 vs. 0.3452`, `Clean FPR 0.1250 vs. 0.1667`) and achieves significant FP reduction vs. `B` (`p = 0.003906`). However, 5 unseen JS cases (`knex`, `mssql`, `spawn('git', ...)`, `Object.assign`, `path_traversal`) were dropped as `inconclusive`, leaving `D`'s recall (`0.3125`) and F1 (`0.4524`) below `B` (`0.6250`, `0.5579`). |

**Decision:** **Do NOT scale to a larger external evaluation yet.** Address the 5 newly exposed JS sink patterns (`knex.raw`, `mssql`, `spawn` non-shell binary with tainted args, `Object.assign` prototype pollution, and `path_traversal` variant) in a subsequent `verifier_v2_2` iteration and validate on a fresh disjoint set. Do not claim production readiness or generalization beyond the tested datasets.
