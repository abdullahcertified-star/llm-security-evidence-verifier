# Phase 14 — Release, Citation & Zenodo Archiving Validation Report

**Repository:** `https://github.com/abdullahcertified-star/llm-security-evidence-verifier`  
**Immutable v1.0 Baseline (`main` & `origin/main`):** `65f0b177ae40f12bf58157c35a4375106718935c`  
**Local Working Branch:** `release/v1.0.0-metadata` *(no commits pushed; `main` untouched)*  
**Author:** `Muhammad Abdullah Rashid` (`Independent Researcher, Faisalabad, Pakistan`; ORCID: `https://orcid.org/0009-0000-7692-7150`)

---

## 1. Baseline Commit Verification

- `git rev-parse main` == `git rev-parse origin/main` == **`65f0b177ae40f12bf58157c35a4375106718935c`** (`554` baseline files).
- `0` rewrites, `0` amends, `0` force-pushes; `D:\qwen` private archive remains untouched (`d96a4107ac9f234184a9360fad4785c26ae504eb`).

## 2. Citation Metadata Validation

- **`CITATION.cff` (`1.2.0`):** Validated via `jsonschema` (`4.26.0`) directly against the official **Citation File Format 1.2.0 JSON Schema** (`https://citation-file-format.github.io/1.2.0/schema.json`) — **PASS**.
- **Factual Accuracy:** Includes exact author name, ORCID (`https://orcid.org/0009-0000-7692-7150`), independent affiliation, version `1.0.0`, `license: Apache-2.0`, `commit: 65f0b177ae40f12bf58157c35a4375106718935c`, and omits `doi` and `date-released` until an actual Zenodo DOI and release date exist.
- **`CITATION.bib` & `RESEARCH_ARTIFACT_METADATA.md`:** Verified consistent with `CITATION.cff` and `paper/manuscript.md` without inventing journal acceptance or DOIs.

## 3. License & Exclusion Verification

- Root `LICENSE` (`Apache-2.0`, `10,317` bytes), root `NOTICE`, and `THIRD_PARTY_NOTICES.md` verified present.
- All `4` modified `PyCQA/bandit` files (`p21_py_01_sql_multiline.py`, `p21_clean_py_01_mark_safe_secure.py`, `p23_py_04_mark_safe_xss.py`, `p23_py_06_os_exec.py`) retain inline Apache-2.0 §4(b) headers.
- `163` curated `MIT` benchmark files and `34` Phase 1 / `demo_app` files (`Apache-2.0`) preserved intact.
- `0 / 56` `semgrep/semgrep-rules` files present; `0 / 44` confidential/submission-admin files present.

## 4. Dataset Integrity & Protected Artifacts

- `553 / 553` baseline hashed files in `PUBLIC_RELEASE_FILE_HASHES.json` matched (`0` mismatches).
- `16 / 16` protected artifacts in `phase7_file_integrity_report.json` matched (`0` mismatches).

## 5. Privacy Audit

- Recursive scan across all non-`.git` files in `D:\evidence-grounded-vulnerability-detection-public\`: **`0` live API keys/tokens/`.env`, `0` unexpected emails** (only `code-quality@python.org` upstream PyCQA attribution and `272915070+abdullahcertified-star@users.noreply.github.com` confirmed GitHub noreply email).

## 6. Reproduction Status

- `experiments/research_phase5/audit_phase3_phase4.py`: `rc = 0` (`p3_discrepancies: []`, `p4_discrepancies: []`).
- `paper/scripts/generate_figures_and_tables.py`: `rc = 0` (`7` SVGs & `7` table pairs).
- `tests.test_verifier`, `tests.test_verifier_v1_1`, `demo_app.test_app`: `rc = 0` (`12 / 12` offline tests passed; `test_verifier_v2.py` & `audit_cross_phase_datasets.py` remain scoped to the private `56`-file Semgrep archive).

## 7. GitHub Release & Zenodo Integration Readiness

- **GitHub Release `v1.0.0`:** [`RELEASE_NOTES_v1.0.0.md`](RELEASE_NOTES_v1.0.0.md) prepared cleanly; **no tags or releases created**.
- **Zenodo Integration:** [`ZENODO_ARCHIVING_GUIDE.md`](ZENODO_ARCHIVING_GUIDE.md) prepared detailing GitHub account connection, repository webhook toggle, release trigger, Version DOI vs. Concept DOI, and post-DOI `CITATION.cff` update; **no external accounts connected or DOIs minted**.

## 8. Remaining Author Decisions Before Execution

1. **Choose `v1.0.0` Tag Target:**
   - **Recommended:** Review, commit, and merge `release/v1.0.0-metadata` (`CITATION.cff`, `CITATION.bib`, `RELEASE_NOTES_v1.0.0.md`, `ZENODO_ARCHIVING_GUIDE.md`, `RESEARCH_ARTIFACT_METADATA.md`, `PHASE14_RELEASE_VALIDATION_REPORT.md`) into `main`, then create GitHub Release `v1.0.0` so Zenodo archives `CITATION.cff` inside the `v1.0.0` zip snapshot (add `date-released` once the release date is finalized).
   - **Alternative:** Tag `v1.0.0` directly on `65f0b177ae40f12bf58157c35a4375106718935c` without `CITATION.cff` in the initial tag.
2. **Authorize GitHub–Zenodo Connection & Release Publication:** Log into `https://zenodo.org` with GitHub (`abdullahcertified-star`), toggle `llm-security-evidence-verifier` **On**, publish `v1.0.0`, and record the minted Version & Concept DOIs.
