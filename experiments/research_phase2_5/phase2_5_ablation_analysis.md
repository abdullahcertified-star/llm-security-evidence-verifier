# Phase 2.5 Ablation Analysis

## 1. Direct Answers to Ablation Research Questions

### 1. How much does guarded Bandit contribute?
**Bandit contributed 100% of the confirmed true positives on this 16-file dataset.**
- `V2_2_full` (with Bandit): Precision `1.0000`, Recall `0.2000`, F1 `0.3333`, Clean FPR `0.0000`.
- `V2_2_ast_only_no_bandit` (without Bandit): Precision `0.0000`, Recall `0.0000`, F1 `0.0000`, Clean FPR `0.0000`.
- Bandit corroborated `p25_py_02_cipher_modes` and `p25_py_03_mako_xss` across all 3 trials without introducing a single false positive on clean controls.

### 2. How much does AST analysis contribute?
On this 16-file dataset, AST analysis confirmed `0/10` vulnerable cases alone (`V2_2_ast_only_no_bandit` Recall `0.0000`) because the 10 unseen files exercised patterns outside the current AST sink rules (PyCrypto cipher modes, Mako templating, `tempfile.mktemp`, Paramiko `AutoAddPolicy`, JS dynamic `obj[method](arg)`, format-string injection, incomplete `.replace()` sanitization, `Buffer(..., noAssert=true)`, and Express `methodOverride` before `csrf`). AST safe-guards still contributed to `0.0000` clean-case FPR.

### 3. Does the ES2020 fallback improve JavaScript detection?
On this 16-file dataset, `V2_2_full` and `V2_2_no_es2020_fallback` produced identical results (`0.0000` JS recall). None of the 5 unseen JS files failed `esprima` due to `?.`/`??`; they were marked `inconclusive` due to missing sink rules for those 5 JS vulnerability classes. (ES2020 fallback remains necessary for files like `p23_js_06_mssql_sqli`, as verified in regression testing.)

### 4. Do constant-string guards reduce false positives?
On this 16-file dataset, `V2_2_full` and `V2_2_no_const_guard` produced identical results (`Precision=1.0000`, `Clean FPR=0.0000`) because the 6 clean controls used `ast.literal_eval`, `secrets`, `defusedxml`, `wss://`, `$1` parameterized SQL, and `spawn('ls', ..., {shell: false})`, which are handled by dedicated safe-guard rules rather than `const_str_vars` alone.

### 5. Does v2.3 improve on v2.2 without sacrificing recall?
**Yes.** On the 16-file held-out set, `V2_3_bandit_guarded` matched `V2_2_full` identically (`Precision=1.0000`, `Recall=0.2000`, `F1=0.3333`, `Clean FPR=0.0000` — zero recall sacrifice). Combined with the Phase 2.5 regression suite (`14/14` passed), `v2.3` eliminates `B307`/`B102` false positives on constant `eval`/`exec` while preserving dynamic `eval`/`exec` recall.

### 6. Which component causes the largest precision-recall trade-off?
**Narrow AST sink coverage on unseen vulnerability patterns** causes the largest recall drop: raw `B_conventional_collab` achieved `0.6000–0.7000` recall (`F1 0.4800–0.5185`) with `1.0000` clean-case FPR, whereas deterministic verification dropped 6 detected vulnerabilities as `inconclusive` (driving recall down to `0.2000` while eliminating all false positives).
