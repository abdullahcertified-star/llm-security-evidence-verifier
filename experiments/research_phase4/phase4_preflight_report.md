# Phase 4 Preflight Report

- **Status:** **PASS**
- **Cases:** `120` (`60` Python, `60` JavaScript; `72` vulnerable, `48` clean controls)
- **SHA-256 Mismatches:** `0`
- **Overlap with Phases 1–3:** `0`
- **Intentional FP-Prone Clean Controls (`B307`/`B102` on constant `eval`/`exec`):** `2` (`p4_clean_py_17_eval_const.py`, `p4_clean_py_18_exec_const.py`)
- **Second Model Family Status:** Unavailable locally (documented in `phase4_run_manifest.json`; only `A`, `B`, `C` + 5 ablations executed).
- **Git HEAD:** `b5707a4a619b23195eb309db67736ccff7cf5104` (`verifier_v2_5`: `f475803ff7847ab1abe5683914abc7660f245de3`)
