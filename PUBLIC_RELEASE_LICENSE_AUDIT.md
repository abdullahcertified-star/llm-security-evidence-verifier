# Public Release Licensing & Compliance Audit (Phase 13.3)

**Target Repository:** `https://github.com/abdullahcertified-star/llm-security-evidence-verifier`  
**Root License Applied:** **Apache License, Version 2.0** ([`LICENSE`](LICENSE), [`NOTICE`](NOTICE))

---

## 1. Licensing Partition in `D:\evidence-grounded-vulnerability-detection-public\`

| Component Group | Count | License & Compliance Status |
| --- | ---: | --- |
| **Root `LICENSE` & `NOTICE`** | `2` | Official **Apache License, Version 2.0** (`10,317` bytes, byte-identical to `licenses/Apache-2.0.txt`) + root `NOTICE` attributing `Copyright 2026 Muhammad Abdullah Rashid` (ORCID `0009-0000-7692-7150`) and preserving `MIT` and `PyCQA/bandit` terms |
| **Author-Written Code, Scripts, Paper, Audits & Logs** | `293` | Licensed under **`Apache-2.0`** per author decision #3 (`0` third-party headers) |
| **Author-Confirmed Phase 1 & `demo_app` Fixtures** | `34` | **`30` `research_phase1/dataset/*` + `4` `demo_app/*`** included under author confirmation of origin (#4) and covered by root **`Apache-2.0`** (`LICENSE`, `NOTICE`) |
| **Author-Curated Benchmark Suites (`MIT` Manifests)** | `163` | Preserved under **`MIT` License** terms as declared in frozen manifests (`Phase 2.5` `6`, `Phase 2.6` `11`, `Phase 3` `38`, `Phase 4` `108`) and quoted verbatim in `NOTICE` |
| **`PyCQA/bandit` Security Fixtures (`Apache-2.0`)** | `51` | Governed by upstream **`Apache-2.0`** (`PyCQA`, commit `cc4f8e86`, no upstream `NOTICE`). `47` verbatim copies + `4` files carrying **inline Apache-2.0 §4(b) modification header notices** added exclusively in this public export ([`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), [`notices/BANDIT_4B_MODIFICATION_NOTICES.txt`](notices/BANDIT_4B_MODIFICATION_NOTICES.txt)) |
| **Compliance & Public-Release Documentation** | `12` | `PUBLIC_RELEASE_*.md/.json`, `THIRD_PARTY_NOTICES.md`, `licenses/Apache-2.0.txt`, `notices/` |

---

## 2. Export-Only Modification Impact on Frozen Phase 2.3 Checksums (`Apache-2.0 §4(b)`)

Applying inline Apache-2.0 §4(b) comment headers in the public export (`Decision 5`) affected `4` Bandit files cleanly without touching private `D:\qwen`:
1. `experiments/research_phase2_1/dataset/p21_py_01_sql_multiline.py` *(Phase 2.1 manifest has no `sha256` column)*
2. `experiments/research_phase2_1/dataset/p21_clean_py_01_mark_safe_secure.py` *(Phase 2.1 manifest has no `sha256` column)*
3. `experiments/research_phase2_3/dataset/p23_py_04_mark_safe_xss.py` *(Adding the 3-line §4(b) header shifts its export bytes & line numbers by `+3`, intentionally differing from private `experiments/research_phase2_3/dataset_manifest.json` `sha256`, which remains preserved untouched verbatim)*
4. `experiments/research_phase2_3/dataset/p23_py_06_os_exec.py` *(Adding the 3-line §4(b) header shifts its export bytes & line numbers by `+3`, intentionally differing from private `experiments/research_phase2_3/dataset_manifest.json` `sha256`)*

All `187 / 187` exported dataset files in **Phases 2.5 (`11`), 2.6 (`16`), 3 (`40`), and 4 (`120`)** retain **100% identical** LF SHA-256 hashes to their frozen manifests.

## 3. Excluded Restricted Files (`56` Semgrep Files)

All `56` historical `semgrep/semgrep-rules` files (`14` P2.1 + `17` P2.3 + `5` P2.5 + `20` P2 Ext) remain **excluded** under `Semgrep Rules License v1.0` ([`PUBLIC_RELEASE_EXCLUSIONS.md`](PUBLIC_RELEASE_EXCLUSIONS.md)).
