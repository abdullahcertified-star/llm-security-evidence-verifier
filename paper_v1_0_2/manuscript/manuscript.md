# Evidence-Grounded Verification for Reducing False Positives in LLM-Based Software Vulnerability Detection

**Sole & Corresponding Author:** Muhammad Abdullah Rashid  
**Affiliation:** Independent Researcher, Faisalabad, Pakistan  
**ORCID iD:** `0009-0000-7692-7150` (`https://orcid.org/0009-0000-7692-7150`)  
**Corresponding Email:** `abdullah.certified@gmail.com`  

## Abstract (Structured)

**Context:** Large Language Models (LLMs) emit many false positives on benign code, and multi-agent collaboration can amplify false-positive alert volume.

**Objective:** Quantify multi-agent false-positive volume amplification and evaluate frozen deterministic verification (`verifier_v2_5`) with a local community `"Uncensored-Aggressive"` fine-tune of `Qwen3.5-4B` (`Q4_K_M`) on single-file Python/JavaScript modules.

**Method:** We freeze an AST sink/guard, source-to-sink, and guarded Bandit verifier across 302 cases (0 exact/normalized overlaps), evaluating Phase 3 (`n = 40`) and Phase 4 (`n = 120`, 3 trials, 5-config ablation) after freeze, alongside `Bandit`, `Semgrep p/default`, standalone `v2.5` AST, and exploratory `llama3.2:3b`.

**Results:** Unverified `Qwen3.5-4B` yields clean FPR of 0.8958 (Phase 3) and 0.9167 (Phase 4; `clean_any_fp = 1.0000`), while multi-agent collaboration increases clean FP volume (`48 -> 62` Phase 3; `139 -> 163` Phase 4) and trial-mean clean FPR (0.9375, 0.9583). Frozen `verifier_v2_5` lowers clean FPR to 0.0000 (Phase 3; exact binomial `p = 3.05e-5` vs. `A` and `B`) and 0.0417 (Phase 4; `p = 2.84e-14`), raising F1 from 0.6911/0.6390 to 0.9001 and from 0.7125/0.6846 to 0.9227 (119/120 consistency; non-significant recall shift -0.0509, 95% CI `[-0.1107, +0.0088]`, exact `p = 0.0781`). Standalone `v2.5` AST reaches 0.8788 F1 (capturing 79.1% of the F1 gain, below a pre-specified 80% threshold). On application suites (`n = 108`, undocumented provenance), paired binary outcomes showed no statistically significant difference detected between `C_qwen_v2_5` and standalone `v2.5` AST (coverage `58/60` vs `56/60`, `b=2, c=0, p=0.5000`; clean `any-FP` `2/48` vs `1/48`, `b=1, c=0, p=1.0000`; low power, does not establish equivalence), whereas Bandit-derived snippets (`n = 12`) drop to 0.4722 recall.

**Conclusions:** Zero-LLM deterministic gating controls 4B local LLM false-positive volume amplification on single-file code; the deterministic analyzer accounts for a substantial share of the gain (79.1%, below the pre-specified 80% threshold; standalone `v2.5` AST reaches 0.8788 F1), the LLM may add a small, model-dependent recall gain (Phase 4 coverage 58/72 vs 64/72, p=0.0703, not statistically significant at the 0.05 level), human review remains essential, and model omissions bound recall.

**Keywords:** Software vulnerability detection; Large language models; False-positive reduction; Static application security testing; Abstract syntax tree verification; Multi-agent systems


## Highlights (Author Summary — ≤ 85 characters per bullet)

- Multi-agent review amplifies clean FP volume (48->62 P3; 139->163 P4).
- Deterministic AST+Bandit gating lowers Qwen3.5-4B clean FPR to 0.0417.
- Frozen verifier_v2_5 raises Phase 4 F1 from 0.6846-0.7125 to 0.9227.
- Standalone AST captures 79.1% of F1 gain (below 80% threshold), no LLM.
- Single-file Py/JS study (Qwen3.5-4B) plus exploratory llama3.2:3b check.


## 1. Introduction

Automated software vulnerability detection faces a persistent precision–recall trade-off. Traditional Static Application Security Testing (SAST) tools provide deterministic rule matching and taint tracking [1, 2], yet excessive false positives and noisy warning presentation frequently lead developers to abandon them [3]. Recent Large Language Models (LLMs) achieve strong semantic recall on vulnerability benchmarks [4, 5], but suffer from non-determinism, unfaithful reasoning, and high false-positive rates on clean code [6].

When multi-agent LLM workflows—such as proposer–reviewer pipelines popularized in software engineering [7, 8]—operate without deterministic grounding, a secondary failure mode emerges: **false-positive volume amplification**. While binary `clean_any_fp` is already 1.0000 in single-model inference (`A_qwen_only`), adding an unverified review pass (`B_conventional_collab`) increases total clean-code FP volume (48 to 62 in Phase 3; 139 to 163 in Phase 4) and worsens trial-mean clean-case FPR from 0.8958 to 0.9375 in Phase 3 and from 0.9167 to 0.9583 in Phase 4.

Hybrid neuro-symbolic verification pairing LLMs with program analysis is already an established direction [9, 10, 11, 12]. Rather than claiming hybrid verification as a new paradigm, we examine an under-evaluated operational regime: **zero-LLM deterministic post-hoc gating** (`verifier_v2_5`) over a **quantized local 4B model** (`Qwen3.5-4B Q4_K_M`) on self-contained Python and JavaScript snippets (10–50 lines). Our contributions are strictly bounded to observed evidence: (1) empirical quantification of multi-agent false-positive volume amplification; (2) frozen-verifier evaluation across 160 cases evaluated after verifier freeze (unique-file exact binomial `p = 3.05e-5` in Phase 3; `p = 2.84e-14` in Phase 4) plus an n = 120 5-configuration ablation and deterministic baseline comparisons; and (3) transparent subgroup, exploratory second-model (`llama3.2:3b`), and error root-cause separation.


## 2. Background and Related Work

Classical static taint analysis [1] and Code Property Graphs [2] establish AST and dataflow foundations, while developer studies confirm that false positives impede SAST adoption [3]. Pre-LLM deep learning detectors suffered from dataset bias [13]. With LLMs, studies on zero-shot repair [14], generated-code security (SALLM) [15], benchmarking [4, 5], and perturbation fragility (SecLLMHolmes) [6] demonstrate high recall paired with elevated clean-code false alarms, while agent frameworks (ChatDev [7], MetaGPT [8]) lack deterministic security gates.

Hybrid static/dynamic pruning is well represented: GPTScan [9] confirms GPT smart-contract logic candidates via static reachability; FuzzSlice [16] prunes C static warnings via function-level fuzzing; LLift [10] applies GPT-4 path constraints to kernel static analysis; IRIS [11] infers CodeQL taint specifications for Java repositories; LATTE [17] applies LLMs to static binary taint slicing; and RepoAudit [12] coordinates tree-sitter traversal with an LLM validator across repositories. By contrast, our verifier performs zero-LLM deterministic AST+Bandit checks locally on single-file Python and JavaScript snippets.


## 3. Research Questions

- **RQ1 (False-Positive Volume Amplification):** Does conventional unverified multi-agent collaboration amplify clean-case false-positive alert volume relative to single-model inference?
- **RQ2 (Evidence-Grounded Verification):** Does frozen deterministic gating (`verifier_v2_5`) significantly reduce clean-case FPR and improve F1 while preserving useful recall?
- **RQ3 (Run-to-Run Consistency):** Does deterministic gating improve 3-trial decision stability (identical per-file `(tp, fp, fn, tn)` outcome tuples across all 3 seeded trials)?
- **RQ4 (Component Attribution):** How do AST sinks/guards, source-to-sink tracking, Bandit corroboration, and evidence fallback contribute in n = 16 and n = 120 ablations?
- **RQ5 (Subgroup Generalization):** Do findings hold across Python/JavaScript and when separating application suites from Bandit-derived snippets?
- **RQ6 (Failure Modes):** What verifier and model mechanisms cause remaining false positives and false negatives?


## 4. Methodology and Experimental Setup


### 4.1 Deterministic Post-Hoc Verification

Raw LLM predictions (`category`, `file_path`, `line`, `cwe`, `evidence`) from `Qwen3.5-4B` are treated as untrusted hypotheses. Under frozen `verifier_v2_5` (Fig. 1), which executes deterministically without invoking any LLM, a finding transitions to **confirmed** only if it passes: (1) workspace-bounded file validation and AST parsing (Python `ast`; JavaScript `esprima` with ES2020 fallback); (2) absence of recognized safe guards (`guard_hit == False`, e.g., parameterized SQL, `weights_only=True`, global regex flags, or `.startsWith` checks); and (3) either an AST sink match (including intra-procedural source-to-sink variable tracking) or a category-matched non-informational Bandit finding (excluding informational or low-signal rules).

Findings failing corroboration or matching a guard become `inconclusive` or `rejected` and are excluded from confirmed alerts. Verified outputs are passed to the developer or orchestration layer for **human security review**, and static evidence verification does **not** constitute runtime exploit validation. Because the verifier only checks LLM-proposed candidates, it cannot recover vulnerabilities the proposing model omits.


![Figure 1](../figures/fig1_architecture_workflow.svg)

***Fig. 1.** System architecture and deterministic evidence-verification workflow.*


### 4.2 Datasets, Environment, and Freeze Protocol

Across Phases 1–4 (Fig. 2, Table 1), 302 single-file Python and JavaScript cases (188 vulnerable, 114 clean; 10–50 lines each) were curated with 0 exact filename, SHA-256, or normalized-code overlaps across 28 pairwise checks. Two token-Jaccard near-duplicates (≥ 0.85) remain, and upstream repository provenance overlaps across phases (notably `PyCQA/bandit` in Phases 2–4), so phases are disjoint by file and normalized code rather than completely independent in source provenance. The verifier evolved from `v2.0` to `v2.5` across Phases 1–2.8 using error analyses on earlier datasets, with `verifier_v2_5` frozen at commit `f475803` (`2026-12-07 14:58 +0500`) before Phases 3 and 4; the whole project timeline spans `2026-12-06` to `2026-12-07` per Git history. Regarding dataset provenance: (1) for the Phase 2–4 application suites, authorship and original provenance have not been conclusively established in the available project records, and it is unknown whether the suites were independently authored, adapted from public examples, or assembled from multiple sources; (2) for clean controls, authorship and exact construction methodology are undocumented in the available records, and independent authorship or construction cannot be confirmed; (3) the ground-truth validation protocol has not been established, and the records do not confirm whether labels were independently reviewed, manually validated, or verified through a documented external process; (4) whether any application-suite or clean-control file was modified after its author had access to verifier output is unknown—Phase 3 (`n = 40`: 20 Python, 20 JavaScript; 24 vulnerable, 16 clean) was evaluated after verifier freeze with its dataset prepared in the same commit (`f475803`, `2026-12-07 14:58 +0500`), which does not establish strict post-freeze dataset independence, and Phase 4 (`n = 120`: 60 Python, 60 JavaScript; 72 vulnerable, 48 clean) was evaluated after verifier freeze (`commit 675b74e`, `2026-12-07 23:13 +0500`, ~8h15m after `f475803`), though commit chronology does not prove that no evaluation files were edited after observing verifier output; (5) the 32 `Phase_1` files recorded as `unknown:32` have unestablished source, authorship, and selection history; (6) whether the verifier author equals the suite author is undetermined from available records (retained as an explicit threat to validity; independent authorship or independent dataset construction is not claimed); and (7) AI assistance in suite creation cannot be ruled out, given the declared use of Antigravity/Gemini for software development and research workflow support—the records do not establish whether AI tools assisted in creating, adapting, labeling, or curating the evaluation suites. All primary runs used local `HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive` (`Q4_K_M`, context 8192, max tokens 1024, thinking disabled) on Windows via `llama.cpp` (`b13019`, Vulkan, AMD Radeon RX 580 8GB) with 3 seeded trials (`[42, 43, 44]` in Phase 4). In addition, a separate **exploratory** second-model evaluation was conducted on Phase 4 (`n = 120`, seeds `[42, 43, 44]`) using `llama3.2:3b` (3B Q4) via Ollama (`127.0.0.1:11434`) under the same prompts and frozen `verifier_v2_5` (Section 5.1). All failed LLM calls (5 in Phase 3; 24 in Phase 4 primary Qwen runs; 62/720 in exploratory `llama3.2:3b`) remain in raw denominators. Phase 4 means follow the unrounded trial-mean convention (`B_conventional_collab` recall = 0.9491, pooled 205/216 = 0.9491). Throughout, we distinguish **file-level observations** (e.g., 180 Python or 180 JS file-trials; unique-file `clean_any_fp`) from **category-level events** (`TP`/`FP`/`FN`/`TN` sums where a single file-trial can incur both an `FN` and an extra-category `FP`).

![Figure 2](../figures/fig2_phase_progression.svg)

***Fig. 2.** Multi-phase research progression and dataset sizes across 302 total cases.*


**Table 1: Dataset composition across Phases 1–4.**

| Phase Dataset | Total | Vulnerable | Clean | Source Repositories / Suites |
| --- | --- | --- | --- | --- |
| Phase_1 | 32 | 20 | 12 | unknown:32 (unestablished source, authorship, and selection history) |
| Phase_2 | 30 | 20 | 10 | PyCQA/bandit:10; semgrep/semgrep-rules:20 |
| Phase_2_1 | 24 | 16 | 8 | PyCQA/bandit:10; semgrep/semgrep-rules:14 |
| Phase_2_3 | 24 | 16 | 8 | PyCQA/bandit:7; semgrep/semgrep-rules:17 |
| Phase_2_5 | 16 | 10 | 6 | PyCQA/bandit:5; phase2_5_clean_controls:6; semgrep/semgrep-rules:5 |
| Phase_2_6_2_7 | 16 | 10 | 6 | PyCQA/bandit:5; phase2_6_clean_controls:6; phase2_6_independent_js:5 |
| Phase_2_8_3 | 40 | 24 | 16 | PyCQA/bandit:2; phase3_app_js:12; phase3_app_py:10; phase3_clean_js:8; phase3_clean_py:8 |
| Phase_4 | 120 | 72 | 48 | PyCQA/bandit:12; phase4_api_js:26; phase4_auth_py:10; phase4_cli_py:10; phase4_config_js:9; phase4_data_py:11; phase4_dom_js:8; phase4_web_py:17; phase4_worker_js:17 |
| Total | 302 | 188 | 114 | 28 pairwise checks: 0 exact/normalized overlaps |


## 5. Results, Subgroups, and Statistical Analysis

Recalculation from raw per-trial records yields zero discrepancies (Table 2, Figs. 3–4). Conventional collaboration increases clean-case FP volume in both Phase 3 (48 → 62 FPs across 3 trials) and Phase 4 (139 → 163 FPs), worsening trial-mean clean-case FPR (0.8958 → 0.9375 and 0.9167 → 0.9583) while lowering F1 (RQ1). However, binary `clean_any_fp` is already 1.0000 in both `A` and `B` (`p = 1.0`); as **exploratory FP-volume evidence** (not a headline finding), an exact two-sided Wilcoxon signed-rank test (exact permutation enumeration over nonzero clean-file pairs) yields `p = 0.0039` (`0.00390625`) in Phase 3 (`n = 16` unique clean files, `n_nonzero = 9`, all `B > A`, `W+ = 45.0, W- = 0`) and `p = 1.91e-6` (`1.9073e-6`) in Phase 4 (`n = 48` unique clean files, `n_nonzero = 20`, all `B > A`, `W+ = 210.0, W- = 0`). Frozen `verifier_v2_5` reduces clean-case FPR to 0.0000 (Phase 3, F1 0.9001) and 0.0417 (Phase 4, F1 0.9227) (RQ2), raising 3-trial consistency in Phase 4 to 119/120 files vs. 98/120 (A) and 87/120 (B) (RQ3; defined in `audit_phase4.py` as identical per-file `(tp, fp, fn, tn)` tuples across all 3 trials, with failed calls retained as empty findings, 0 missing observations, and `C` scoring confirmed alerts only vs. raw findings in `A`/`B`, so consistency measures run-to-run outcome stability rather than accuracy alone). Pooled Phase 4 per-language metrics under `C_qwen_v2_5` are JavaScript F1 = 0.9444 (102 TP, 6 FP, 6 FN, 66 TN category-level events across 180 file-trial observations; Clean FPR 0.0833) and Python F1 = 0.8990 (89 TP, 1 FP, 19 FN, 72 TN; Clean FPR 0.0000). Across the 180 Python file-trial observations (60 files × 3 trials), category-level scoring yields 181 events (89 + 1 + 19 + 72) because one vulnerable file (`p4_py_07_shelve_open`, Trial 3) incurred both FN = 1 (missed `insecure_deserialization`) and FP = 1 (spurious `path_traversal`).


**Table 2: Main experimental results (3 trials per configuration; unrounded trial means).**

| Phase | Configuration | Precision | Recall | F1 | Clean-Case FPR | FNR |
| --- | --- | --- | --- | --- | --- | --- |
| Phase 3 (n=40) | A_qwen_only | 0.5503 ± 0.0239 | 0.9306 ± 0.0240 | 0.6911 ± 0.0126 | 0.8958 ± 0.0955 | 0.0694 |
| Phase 3 (n=40) | B_conventional_collab | 0.4831 ± 0.0259 | 0.9444 ± 0.0240 | 0.6390 ± 0.0243 | 0.9375 ± 0.0625 | 0.0556 |
| Phase 3 (n=40) | C_evidence_v2_4 | 0.9235 ± 0.0250 | 0.8333 ± 0.0000 | 0.8760 ± 0.0111 | 0.0000 ± 0.0000 | 0.1667 |
| Phase 3 (n=40) | D_evidence_v2_5 | 0.9268 ± 0.0240 | 0.8750 ± 0.0000 | 0.9001 ± 0.0112 | 0.0000 ± 0.0000 | 0.1250 |
| Phase 4 (n=120) | A_qwen_only | 0.5755 ± 0.0036 | 0.9352 ± 0.0080 | 0.7125 ± 0.0004 | 0.9167 ± 0.0000 | 0.0648 |
| Phase 4 (n=120) | B_conventional_collab | 0.5355 ± 0.0114 | 0.9491 ± 0.0080 | 0.6846 ± 0.0081 | 0.9583 ± 0.0208 | 0.0509 |
| Phase 4 (n=120) | C_qwen_v2_5 | 0.9646 ± 0.0087 | 0.8843 ± 0.0080 | 0.9227 ± 0.0084 | 0.0417 ± 0.0000 | 0.1157 |

*Note:* Values report unrounded 3-trial means (± std across the 3 seeded trials, capturing seed-sampling variance only and collapsing to `0.0000` when all 3 trials agree; unique-file Wilson 95% CIs are reported in Table 3). Under pooled 3-trial category-level aggregation (`ΣTP / (ΣTP + ΣFP)`), Phase 4 Precision is 0.5755 (202/351) for `A_qwen_only`, 0.5352 (205/383) for `B_conventional_collab`, and 0.9646 (191/198) for `C_qwen_v2_5`.


![Figure 3](../figures/fig3_p3_vs_p4_performance.svg)

***Fig. 3.** Phase 3 (n=40) vs. Phase 4 (n=120) Precision, Recall, F1, and Clean-Case FPR.*


![Figure 4](../figures/fig4_precision_recall_tradeoff.svg)

***Fig. 4.** Precision vs. Recall trade-off across Phase 3 and Phase 4 configurations.*

Treating unique files (n = 40 and n = 120) as independent units rather than repeated file-trial observations, bounded Wilson 95% CIs and two-sided exact binomial paired sign tests (Table 3) confirm statistically significant clean-file `any-FP` reduction in all verifier comparisons against ungated LLM outputs: `b = 16, c = 0, p = 3.05e-5` vs. both `A` and `B` in Phase 3 (`n = 16` unique clean files), and `b = 46, c = 0, p = 2.84e-14` (`p < 1e-10`) vs. both `A` and `B` in Phase 4 (`n = 48` unique clean files). Because `A` and `B` both have 100% `clean_any_fp` while standalone `v2.5` AST reaches a comparable rate without an LLM (`0/16` in Phase 3; `1/48` in Phase 4), these tests show the benefit of deterministic gating over ungated LLM output, not over a deterministic filter alone. For Phase 4 recall cost (`A` vs. `C`, `n = 72` unique vulnerable files), the trial-level recall reduction of `-0.0509` (`0.9352` to `0.8843`) has a unique-file paired-difference 95% t-CI of `[-0.1107, +0.0088]` (`df = 71`) and an exact two-sided Wilcoxon signed-rank `p = 0.0781` (`n_nonzero = 8, W = 6.0`; non-significant, no significance claim). Under binary `at-least-one-trial` coverage (`sum(tp) > 0`), `A` covers `69/72` (`0.9583`) vs. `C` `64/72` (`0.8889`), yielding `b = 5, c = 0, p = 0.0625` (borderline).


**Table 3: Unique-file Wilson 95% confidence intervals and exact two-sided binomial paired sign tests (testing clean any-FP on n = 16 / n = 48 clean files and at-least-one-trial coverage on n = 24 / n = 72 vulnerable files).**

| Phase | Configuration | At-Least-One-Trial Coverage (Wilson 95% CI) | Clean Any-FP Rate (Wilson 95% CI) | Exact Paired Binomial Sign Test vs. Verifier (Unique Files) |
| --- | --- | --- | --- | --- |
| Phase 3 (n=40) | A_qwen_only | 0.9583 [0.7976, 0.9926] | 1.0000 [0.8064, 1.0000] | Clean Any-FP vs. D: b=16, c=0, p=3.05e-5; Cov: b=2, c=0, p=0.5000 |
| Phase 3 (n=40) | B_conventional_collab | 0.9583 [0.7976, 0.9926] | 1.0000 [0.8064, 1.0000] | Clean Any-FP vs. D: b=16, c=0, p=3.05e-5; Cov: b=2, c=0, p=0.5000 |
| Phase 3 (n=40) | D_evidence_v2_5 | 0.8750 [0.6900, 0.9566] | 0.0000 [0.0000, 0.1936] | Target |
| Phase 4 (n=120) | A_qwen_only | 0.9583 [0.8845, 0.9857] | 1.0000 [0.9259, 1.0000] | Clean Any-FP vs. C: b=46, c=0, p=2.84e-14; Cov: b=5, c=0, p=0.0625 |
| Phase 4 (n=120) | B_conventional_collab | 0.9583 [0.8845, 0.9857] | 1.0000 [0.9259, 1.0000] | Clean Any-FP vs. C: b=46, c=0, p=2.84e-14; Cov: b=5, c=0, p=0.0625 |
| Phase 4 (n=120) | C_qwen_v2_5 | 0.8889 [0.7958, 0.9426] | 0.0417 [0.0115, 0.1398] | Target |

Subgroup analysis on Phase 4 (Table 4, Fig. 5) distinguishes the combined application suites (`application_suite_only`, n = 108; Precision, Recall, and F1 = 0.9667) from its language strata: `python_application_suite` (n = 48) achieves 1.0000 Precision, Recall, and F1 with 0.0000 Clean FPR, whereas `javascript_application_suite` (n = 60) achieves 0.9444 Precision, Recall, and F1 with 0.0833 Clean FPR. By contrast, `bandit_derived_only` (n = 12) drops to 0.4722 recall (F1 0.6296) and drives 19 of 25 pooled FNs (RQ5).


**Table 4: Phase 4 subgroup performance for C_qwen_v2_5 (pooled across 3 trials).**

| Subgroup | Cases | TP | FP | FN | TN | Precision | Recall | F1 | Clean FPR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| application_suite_only | 108 | 174 | 6 | 6 | 138 | 0.9667 | 0.9667 | 0.9667 | 0.0417 |
| bandit_derived_only | 12 | 17 | 1 | 19 | 0 | 0.9444 | 0.4722 | 0.6296 | N/A |
| python_application_suite | 48 | 72 | 0 | 0 | 72 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| javascript_application_suite | 60 | 102 | 6 | 6 | 66 | 0.9444 | 0.9444 | 0.9444 | 0.0833 |
| clean_controls_only | 48 | 0 | 6 | 0 | 138 | n/a | n/a | n/a | 0.0417 |

*Note:* `Cases` denotes unique source files per subgroup, whereas `TP`, `FP`, `FN`, and `TN` sum outcomes pooled across three independent trials (e.g., 108 unique application-suite files × 3 trials = 324 pooled observations: 174 + 6 + 6 + 138 = 324), which is why pooled counts exceed unique case counts.


![Figure 5](../figures/fig5_p4_subgroup_performance.svg)

***Fig. 5.** Phase 4 application-suite vs. Bandit-derived and per-language subgroup results.*


### 5.1 Deterministic Baselines, Majority-Vote Mitigation, and Exploratory Second Model

To contextualize `verifier_v2_5`, Table 8 compares standalone deterministic analyzers (`Bandit`, `Semgrep 1.189.0 --config p/default`, and standalone `v2.5` AST without LLM proposals) and `>=2/3` majority-vote mitigation across `A` and `B`, explicitly labeling whether each row is scored at the **category** or **file** level. Standalone `Bandit` covers Python only (`F1 = 0.4742` `[category]` / `0.5200` `[file]` on all 120 Phase 4 files; `F1 = 0.7541` `[category]` on the 60 Python files), while `Semgrep p/default` reaches `F1 = 0.7692` `[file]` in Phase 3 and `0.6842` `[file]` in Phase 4 (`clean_any_fp = 3/48 = 0.0625`). Majority voting (`>=2/3` trials) leaves `clean_any_fp` high (`0.8958` for `A`, `0.9792` for `B` in Phase 4). Excluding the 12 `PyCQA/bandit`-derived files (where Bandit's own test cases are circular for the Bandit baseline) leaves `n = 108` application-suite files: standalone `Bandit` drops to `F1 = 0.4304` (`[category]`/`[file]`) and `Semgrep p/default` reaches `F1 = 0.7010` `[file]`; Table 8 also lists standalone `v2.5` AST (a single deterministic run over 108 files: `F1 = 0.9573` `[category]`) and `C_qwen_v2_5` (pooled over 3 trials, 324 observations: `F1 = 0.9667` `[category]`), whose F1 values do not share a common aggregation basis and are not directly compared. On the 108 application-suite files, paired binary outcomes showed no statistically significant difference detected between `C_qwen_v2_5` and standalone `v2.5` AST (coverage 58/60 vs 56/60, b=2, c=0, p=0.5000; clean any-FP 2/48 vs 1/48, b=1, c=0, p=1.0000). With so few discordant pairs, these tests have little power and do not establish equivalence. Moreover, these app-suite-only results carry an explicit **provenance caveat**: suite authorship, label validation, and whether any files were edited after observing verifier output are undocumented in available records, and independent authorship or construction is not claimed.

**Table 8: Deterministic analyzer baselines and majority-vote mitigation (with explicit scoring level).**

| Dataset / Scope | Method | Scoring Level | Precision | Recall | F1 | Clean Any-FP |
| --- | --- | --- | --- | --- | --- | --- |
| Phase 3 (n=40) | Bandit standalone (all) | [category] | 0.7500 | 0.2500 | 0.3750 | 0/16 (0.0000) |
| Phase 3 (Py, n=20) | Bandit standalone (Python) | [category] | 0.7500 | 0.5000 | 0.6000 | 0/8 (0.0000) |
| Phase 3 (n=40) | Semgrep p/default | [file] | 1.0000 | 0.6250 | 0.7692 | 0/16 (0.0000) |
| Phase 3 (n=40) | v2.5 AST standalone (no LLM) | [category] | 0.9545 | 0.8750 | 0.9130 | 0/16 (0.0000) |
| Phase 3 (n=40) | A_qwen_only (>=2/3 majority) | [category] | 0.5789 | 0.9167 | 0.7097 | 13/16 (0.8125) |
| Phase 3 (n=40) | B_conventional_collab (>=2/3 maj.) | [category] | 0.5111 | 0.9583 | 0.6667 | 15/16 (0.9375) |
| Phase 4 All (n=120) | Bandit standalone (all) | [category] | 0.9200 | 0.3194 | 0.4742 | 2/48 (0.0417) |
| Phase 4 All (n=120) | Bandit standalone (all) | [file] | 0.9286 | 0.3611 | 0.5200 | 2/48 (0.0417) |
| Phase 4 All (Py, n=60) | Bandit standalone (Python) | [category] | 0.9200 | 0.6389 | 0.7541 | 2/24 (0.0833) |
| Phase 4 All (n=120) | Semgrep p/default | [file] | 0.9286 | 0.5417 | 0.6842 | 3/48 (0.0625) |
| Phase 4 All (n=120) | v2.5 AST standalone (no LLM) | [category] | 0.9667 | 0.8056 | 0.8788 | 1/48 (0.0208) |
| Phase 4 All (n=120) | A_qwen_only (>=2/3 majority) | [category] | 0.6018 | 0.9444 | 0.7351 | 43/48 (0.8958) |
| Phase 4 All (n=120) | B_conventional_collab (>=2/3 maj.) | [category] | 0.5702 | 0.9583 | 0.7150 | 47/48 (0.9792) |
| Phase 4 App-Suite (n=108)* | Bandit standalone (app-suite) | [category] | 0.8947 | 0.2833 | 0.4304 | 2/48 (0.0417) |
| Phase 4 App-Suite (n=108)* | Bandit standalone (app-suite) | [file] | 0.8947 | 0.2833 | 0.4304 | 2/48 (0.0417) |
| Phase 4 App-Suite (Py, n=48)* | Bandit standalone (Python app) | [category] | 0.8947 | 0.7083 | 0.7907 | 2/24 (0.0833) |
| Phase 4 App-Suite (n=108)* | Semgrep p/default (app-suite) | [file] | 0.9189 | 0.5667 | 0.7010 | 3/48 (0.0625) |
| Phase 4 App-Suite (n=108)* | v2.5 AST standalone (app-suite) | [category] | 0.9825 | 0.9333 | 0.9573 | 1/48 (0.0208) |
| Phase 4 App-Suite (n=108)* | C_qwen_v2_5 pipeline (app-suite) | [category] | 0.9667 | 0.9667 | 0.9667 | 2/48 (0.0417) |

*The `C_qwen_v2_5` F1 value is pooled over three trials, whereas standalone `v2.5` AST is a single deterministic run; therefore, their F1 values are not directly comparable.* *\*Provenance caveat: `Phase 4 App-Suite (n=108)` excludes the 12 `PyCQA/bandit` files; suite authorship, label validation, and pre/post-verifier edit history are undocumented in available records, and independent construction is not claimed. On these 108 files, Bandit `[category]` and `[file]` scores are identical (`TP=17, FP=2, FN=43, TN=46`) by direct computation because every Bandit hit on a vulnerable app-suite file mapped to the ground-truth category, whereas all 3 `[file]`-vs-`[category]` differences (`B614`, `B312`, `B323`) occurred in the 12 `PyCQA/bandit` files.*

As a separately reported **exploratory** cross-model check (Table 9), we evaluated `llama3.2:3b` (3B Q4 via Ollama, distinct from the primary 4B `Qwen3.5-4B` `Q4_K_M` `llama.cpp` Vulkan runs) on Phase 4 (`n = 120`, seeds `[42, 43, 44]`, identical prompts and frozen `verifier_v2_5`). Four methodological disclosures apply: (1) `A` evaluates Pass 1 only (`29/360` failed Pass-1 calls retained as empty; `331/360` successful), whereas `B` and `C` evaluate Pass 1 + Pass 2 (`62/720` failed calls retained: `29` Pass 1 + `33` Pass 2, `0` refusals); because `7` file-trials failed in both Pass 1 and Pass 2, `29 + 33 - 7 = 55/360` distinct file-trials in `B` and `55/360` distinct file-trials in `C` had at least one failed pass (`305/360` file-trials had zero failures in either pass); (2) because `llama3.2:3b` frequently emitted integer CWEs (e.g., `89`), `int -> "CWE-{int}"` coercion was applied identically once at parse time prior to `A`, `B`, and `C`; (3) `A` evaluates **Pass 1 only** (`TP = 154`), whereas `B` (`TP = 172`) and `C` (`TP = 157`) evaluate **Pass 1 + Pass 2**—gating Pass 1 alone with `verifier_v2_5` yields `TP = 138 <= 154` (`FP = 4, FN = 78, TN = 140`), and `C` gained `18` Pass-2-verified TPs while losing `15` Pass-1 TPs (`net +3`, `154 + 18 - 15 = 157`); and (4) successful-call-only metrics are reported alongside all-call metrics. Consistent with `Qwen3.5-4B`, `B` increases clean FP volume (`132 -> 188`) and `C` reduces `clean_any_fp` from `48/48` (`1.0000`) to `2/48` (`0.0417`, `p = 2.84e-14`), raising all-call F1 from `0.5569` (`A`) / `0.5200` (`B`) to `0.8284` (`C`)—though `llama3.2:3b` `C` (`0.8284`) remains below standalone `v2.5` AST (`0.8788`).

**Table 9: Exploratory second-model evaluation (llama3.2:3b 3B Q4 via Ollama on Phase 4, n=120 x 3 trials).**

| Configuration | Scope / Denominator | Precision | Recall | F1 | Clean Any-FP / Totals |
| --- | --- | --- | --- | --- | --- |
| A_llama32_only (Pass 1) | All 360 obs (Pass 1 only; 29/360 failed Pass-1 calls kept) | 0.4569 | 0.7129 | 0.5569 | 48/48 (1.0000); TP=154, FP=183 |
| B_llama32_collab (P1+P2) | All 360 obs (P1+P2; 62/720 fails kept; 55/360 file-trials affected) | 0.3861 | 0.7963 | 0.5200 | 48/48 (1.0000); TP=172, FP=274 |
| C_llama32_v2_5 (P1+P2) | All 360 obs (P1+P2; 62/720 fails kept; 55/360 file-trials affected) | 0.9636 | 0.7268 | 0.8284 | 2/48 (0.0417); TP=157, FP=6 |
| C_llama32_v2_5 (Pass 1 only) | Gate-only check on Pass 1 (29/360 Pass-1 fails kept) | 0.9718 | 0.6389 | 0.7709 | TP=138, FP=4, FN=78, TN=140 |
| A_llama32_only (Pass 1) | Successful Pass-1 calls only (n=331) | 0.4570 | 0.7778 | 0.5757 | TP=154, FP=183, FN=44, TN=1 |
| B_llama32_collab (P1+P2) | Successful file-trials only (n=305; 0 failed passes) | 0.4045 | 0.8750 | 0.5533 | TP=161, FP=237, FN=23, TN=0 |
| C_llama32_v2_5 (P1+P2) | Successful file-trials only (n=305; 0 failed passes) | 0.9735 | 0.7989 | 0.8776 | TP=147, FP=4, FN=37, TN=117 |


## 6. Ablation Study and Error Root-Cause Analysis

Table 5 compiles historical ablations from Phases 2.5 and 2.7 (n = 16 each) alongside the controlled 5-configuration Phase 4 ablation (n = 120; Fig. 6 visualizes Phase 4 only). Because Phases 2.5, 2.7, and 4 were run on distinct datasets and under different verifier baselines, cross-phase rows are not directly comparable as a single controlled experiment. Within Phase 4, removing source-to-sink tracking (F1 0.8737, -0.0490) or Bandit corroboration (F1 0.8850, -0.0377) reduces recall, and Bandit-only verification collapses recall to 0.3009 (F1 0.4529). Notably, `V2_5_no_evidence_fallback` matches `V2_5_full` (0.0000 delta), showing fallback heuristics added no Phase 4 gain (RQ4). Comparing standalone `v2.5` AST (`F1 = 0.8788`, Table 8) to `C_qwen_v2_5` (`F1 = 0.9227`) over `A_qwen_only` (`F1 = 0.7125`), standalone AST captures `79.1%` (`0.1663 / 0.2102`) of `C`'s F1 gain, just under the pre-specified `80%` threshold (`58/72` vs. `64/72` coverage, `b = 1, c = 7, p = 0.0703`), so we do not claim it accounts for most of the gain. On the 108 application-suite files, paired binary outcomes showed no statistically significant difference detected between `C_qwen_v2_5` and standalone `v2.5` AST (coverage 58/60 vs 56/60, b=2, c=0, p=0.5000; clean any-FP 2/48 vs 1/48, b=1, c=0, p=1.0000). With so few discordant pairs, these tests have little power and do not establish equivalence. This application-suite comparison remains subject to the undocumented suite-provenance caveat (Section 4.2).


**Table 5: Ablation study results across Phases 2.5, 2.7, and Phase 4 (n=120).**

| Phase | Configuration | Precision | Recall | F1 | Clean-Case FPR |
| --- | --- | --- | --- | --- | --- |
| Phase 2.5 (n=16) | V2_1_baseline | 1.0000 | 0.2000 | 0.3333 | 0.0000 |
| Phase 2.5 (n=16) | V2_2_full | 1.0000 | 0.2000 | 0.3333 | 0.0000 |
| Phase 2.5 (n=16) | V2_2_no_es2020_fallback | 1.0000 | 0.2000 | 0.3333 | 0.0000 |
| Phase 2.5 (n=16) | V2_2_no_const_guard | 1.0000 | 0.2000 | 0.3333 | 0.0000 |
| Phase 2.5 (n=16) | V2_2_ast_only_no_bandit | undefined (no predictions) | 0.0000 | 0.0000 | 0.0000 |
| Phase 2.5 (n=16) | V2_3_bandit_guarded | 1.0000 | 0.2000 | 0.3333 | 0.0000 |
| Phase 2.7 (n=16) | V2_3_baseline | 1.0000 | 0.5000 | 0.6667 | 0.0000 |
| Phase 2.7 (n=16) | V2_4_full | 1.0000 | 0.6000 | 0.7500 | 0.0000 |
| Phase 2.7 (n=16) | V2_4_ast_only | 1.0000 | 0.5000 | 0.6667 | 0.0000 |
| Phase 2.7 (n=16) | V2_4_bandit_only | 0.6667 | 0.2000 | 0.3077 | 0.1667 |
| Phase 2.7 (n=16) | V2_4_no_source_to_sink | 1.0000 | 0.5000 | 0.6667 | 0.0000 |
| Phase 2.7 (n=16) | V2_4_no_evidence_fallback | 1.0000 | 0.6000 | 0.7500 | 0.0000 |
| Phase 4 (n=120) | V2_5_full | 0.9646 | 0.8843 | 0.9227 | 0.0417 |
| Phase 4 (n=120) | V2_5_ast_only | 0.9620 | 0.8194 | 0.8850 | 0.0417 |
| Phase 4 (n=120) | V2_5_bandit_only | 0.9155 | 0.3009 | 0.4529 | 0.0417 |
| Phase 4 (n=120) | V2_5_no_source_to_sink | 0.9611 | 0.8009 | 0.8737 | 0.0417 |
| Phase 4 (n=120) | V2_5_no_evidence_fallback | 0.9646 | 0.8843 | 0.9227 | 0.0417 |

*Note:* Phases 2.5 (n = 16), 2.7 (n = 16), and 4 (n = 120) represent historical ablation experiments conducted under different datasets and evaluation conditions rather than a single controlled comparison; cross-phase differences reflect both verifier revisions and dataset changes. Identical Phase 2.5 rows (`F1 = 0.3333`) reflect 0% JavaScript detection on that `n = 16` set. In Phase 4, `V2_5_bandit_only` clean-case FPR (`0.0417`) arises from Bandit `B307` and `B102` flagging constant string literals in `p4_clean_py_17_eval_const` and `p4_clean_py_18_exec_const` without an AST constant-string guard.


![Figure 6](../figures/fig7_ablation_results.svg)

***Fig. 6.** Phase 4 five-configuration component ablation results (n=120, 3 trials per config).*

All 31 pooled Phase 4 error observations / 32 error events (`p4_py_07_shelve_open` Trial 3 = `FN + FP`) under `C_qwen_v2_5` (Table 6, Fig. 7) decompose into (RQ6): 2 clean-control JS FPs (`p4_clean_js_15_path_startswith` proximity sink overriding `.startsWith`; `p4_clean_js_24_settimeout_fn` arrow callback triggering `not _is_literal`), 5 verifier FN gaps (JS `NewExpression`, nested `makeQuery` return, unmapped Bandit rules `B614`, `B312`, `B323`), 3 LLM omissions (`p4_py_01`, `p4_py_04`, `p4_py_08` with 0 LLM proposals), and 1 mixed Trial 3 failure (`p4_py_07_shelve_open`).


**Table 6: Phase 4 error and root-cause breakdown (C_qwen_v2_5).**

| Case ID | Error (Trials) | GT Category | Root Cause | Mechanism |
| --- | --- | --- | --- | --- |
| p4_clean_js_15_path_startswith | FP (3/3) | Clean | Verifier failure | Adjacent path.resolve/readFileSync sinks override .startsWith guard |
| p4_clean_js_24_settimeout_fn | FP (3/3) | Clean | Verifier failure | ArrowFunctionExpression triggers not _is_literal(args[0]) on setTimeout |
| p4_js_06_nested_sqli | FN (3/3) | sql_injection | Verifier failure | Inter-procedural makeQuery(dept) return not tracked by JS AST sink |
| p4_js_13_new_function | FN (3/3) | code_injection | Verifier failure | NewExpression for new Function(...) not visited by js_engine.py |
| p4_py_06_pytorch_load | FN (3/3) | insecure_deserialization | Verifier failure | Bandit B614 (torch.load) missing from _BANDIT_RULE_TO_CAT |
| p4_py_09_telnetlib | FN (3/3) | insecure_config | Verifier failure | Bandit B312 (telnetlib.Telnet) missing; B401 is informational |
| p4_py_10_unverified_ctx | FN (3/3) | insecure_config | Verifier failure | Bandit B323 (ssl._create_unverified_context) missing from rule map |
| p4_py_01_os_spawn | FN (3/3) | command_injection | Model failure | Qwen3.5-4B emitted 0 findings in all 3 trials |
| p4_py_04_popen_wrap | FN (3/3) | command_injection | Model failure | Qwen3.5-4B emitted 0 findings on deprecated Python 2 APIs |
| p4_py_07_shelve_open | FN (1/3) | insecure_deserialization | Mixed cause | Trial 3 model omission + os.path.join FP on TemporaryDirectory |
| p4_py_08_ssl_ver | FN (3/3) | insecure_config | Model failure | Qwen3.5-4B emitted 0 findings in all 3 trials |


![Figure 7](../figures/fig6_p4_error_breakdown.svg)

***Fig. 7.** Distribution of Phase 4 false positives and false negatives by root cause (31 error observations / 32 error events; `p4_py_07_shelve_open` Trial 3 = FN + FP).*


## 7. Discussion, Threats to Validity, Limitations, and Conclusion

Deterministic zero-LLM post-hoc verification substantially reduces false-positive alert volume for local `Qwen3.5-4B` across the evaluated single-file Python and JavaScript datasets, without replacing standalone static analyzers or human security review. Across Phase 4, the deterministic analyzer accounts for a substantial share of the gain (`79.1%`, below the pre-specified `80%` threshold; standalone `v2.5` AST reaches `0.8788` F1 with no LLM), and the LLM may add a small, model-dependent recall gain (Phase 4 coverage 58/72 vs 64/72, p=0.0703, not statistically significant at the 0.05 level). Key threats and boundaries (Table 7) prohibit broad claims: (1) primary evaluation uses one quantized local model (`Qwen3.5-4B Q4_K_M`), supplemented only by an exploratory `llama3.2:3b` check where `8.6%` of calls failed schema validation and `C` F1 (`0.8284`) fell below standalone `v2.5` AST (`0.8788`); (2) single-file 10–50 line snippets rather than multi-file repositories; (3) Python and JavaScript only; (4) post-hoc recall ceiling when the LLM omits vulnerabilities; (5) research prototype not ready for production deployment; (6) limited statistical power on small non-tied counts (e.g., `b = 5` for Phase 4 coverage; `n_nonzero = 8` for per-file recall differences; `b = 2, c = 0` for application-suite coverage and `b = 1, c = 0` for application-suite clean `any-FP`); and (7) undocumented dataset provenance and label validation (whether the verifier author equals the suite author, whether suites were edited after seeing verifier output, and whether AI tools assisted in suite creation are undetermined from available records), so **results should be read as an engineering evaluation on single-file snippets of incompletely documented provenance, not as an independent benchmark**. Future work should address these gaps via SAST candidate pre-seeding, multi-file call-graph benchmarks, and broader multi-model evaluation.


**Table 7: Threats to validity and explicit scope boundaries.**

| Validity Type | Threat | Mitigation / Explicit Boundary |
| --- | --- | --- |
| Construct | LLM failure handling & category mapping | Preserved all 5 (P3), 24 (P4 Qwen), and P4 llama3.2:3b failed calls in raw scoring (29/360 Pass 1 for A; 62/720 across 55/360 distinct file-trials for B/C); deterministic category-to-Bandit mapping |
| Internal | Post-hoc tuning / overfitting | Verifier v2.5 frozen at commit f475803 prior to Phase 3 & Phase 4 evaluation; 0 parameter edits |
| Internal | Suite authorship & label provenance | Dataset provenance and label validation are undocumented; verifier author = suite author is undetermined from available records. Retain as an explicit threat to validity; independent authorship or independent dataset construction is not claimed |
| Internal | Repeated-trial non-independence | Separated n=3 trial std from n=40/n=120 unique-file Wilson 95% CIs, paired t-CI `[-0.1107, +0.0088]`, and exact tests |
| External | Single-file snippet scope | Benchmarks are 10-50 line single-file modules; multi-file/production generalization is NOT claimed |
| External | Small-model scope (4B/3B Q4) | Primary runs use Qwen3.5-4B Q4_K_M; exploratory llama3.2:3b check is separately reported; frontier models remain future work |


## CRediT Authorship Contribution Statement

**Muhammad Abdullah Rashid (Sole Author):** Conceptualization, Methodology, Software, Investigation, Validation, Data curation, Formal analysis, Visualization, Writing – original draft, Writing – review & editing, Project administration.


## Declaration of Competing Interest

The author declares no financial or non-financial competing interests that could have appeared to influence the work reported in this paper.


## Declaration of generative AI and AI-assisted technologies in the writing process

Generative AI tools, including Antigravity/Gemini, were used to assist with software development, research workflow support, and manuscript drafting. Qwen3.5-4B was used as the experimental model evaluated in this study. AI assistance in suite creation cannot be ruled out, given the declared use of Antigravity/Gemini for software development and research workflow support. The records do not establish whether AI tools assisted in creating, adapting, labeling, or curating the evaluation suites. The author reviewed and takes responsibility for the research methodology, interpretation of results, and final manuscript.


## Funding

This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.


## Data Availability

The research software, associated reproducibility materials, and publicly distributable research artifacts are available at [https://github.com/abdullahcertified-star/llm-security-evidence-verifier](https://github.com/abdullahcertified-star/llm-security-evidence-verifier). The `v1.0.1` software release is archived on Zenodo at [https://zenodo.org/records/25100489](https://zenodo.org/records/25100489) (version DOI: [https://doi.org/10.5281/zenodo.25100489](https://doi.org/10.5281/zenodo.25100489); concept DOI: [https://doi.org/10.5281/zenodo.25100488](https://doi.org/10.5281/zenodo.25100488); `Apache-2.0` software license with preserved `MIT` benchmark suites and `Apache-2.0` `PyCQA/bandit` attributions). Third-party materials subject to separate licensing restrictions (specifically historical `semgrep/semgrep-rules` extracts under `Semgrep Rules License v1.0`) are not redistributed.


## References

[1] Livshits, V. Benjamin and Lam, Monica S., "Finding Security Vulnerabilities in Java Applications with Static Analysis," Proceedings of the 14th USENIX Security Symposium (USENIX Security '05), 2005. https://www.usenix.org/conference/14th-usenix-security-symposium/finding-security-vulnerabilities-java-applications-static

[2] Yamaguchi, Fabian and Golde, Nico and Arp, Daniel and Rieck, Konrad, "Modeling and Discovering Vulnerabilities with Code Property Graphs," 2014 IEEE Symposium on Security and Privacy (S&P), 2014. doi:10.1109/SP.2014.44

[3] Johnson, Brittany and Song, Yoonki and Murphy-Hill, Emerson and Bowdidge, Robert, "Why Don't Software Developers Use Static Analysis Tools to Find Bugs?," Proceedings of the 35th International Conference on Software Engineering (ICSE), 2013. doi:10.1109/ICSE.2013.6606613

[4] Zhou, Xin and Zhang, Ting and Lo, David, "Large Language Model for Vulnerability Detection: Emerging Results and Future Directions," Proceedings of the 2024 ACM/IEEE 44th International Conference on Software Engineering: New Ideas and Emerging Results (ICSE-NIER '24), 2024. doi:10.1145/3639476.3639762

[5] Tamberg, Karl and Bahşi, Hayretdin, "Harnessing Large Language Models for Software Vulnerability Detection: A Comprehensive Benchmarking Study," IEEE Access, 13, pp. 29698–29717, 2025. doi:10.1109/ACCESS.2025.3541146

[6] Ullah, Saad and Han, Mingji and Pujar, Saurabh and Pearce, Hammond and Coskun, Ayse and Stringhini, Gianluca, "LLMs Cannot Reliably Identify and Reason About Security Vulnerabilities (Yet?): A Comprehensive Evaluation, Framework, and Benchmarks," 2024 IEEE Symposium on Security and Privacy (S&P), pp. 862–880, 2024. doi:10.1109/SP54263.2024.00210

[7] Qian, Chen and Liu, Wei and Liu, Hongzhang and Chen, Nuo and Dang, Yufan and Li, Jiahao and Yang, Cheng and Chen, Weize and Su, Yusheng and Cong, Xin and Xu, Juyuan and Li, Dahai and Liu, Zhiyuan and Sun, Maosong, "ChatDev: Communicative Agents for Software Development," Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (ACL), 2024. doi:10.18653/v1/2024.acl-long.810

[8] Hong, Sirui and Zhuge, Mingchen and Chen, Jonathan and Zheng, Xiawu and Cheng, Yuheng and Wang, Jinlin and Zhang, Ceyao and Wang, Zili and Yau, Steven Ka Shing and Lin, Zijuan and Zhou, Liyang and Ran, Chenyu and Xiao, Lingfeng and Wu, Chenglin and Schmidhuber, Jürgen, "MetaGPT: Meta Programming for a Multi-Agent Collaborative Framework," International Conference on Learning Representations (ICLR), 2024. doi:10.48550/arXiv.2308.00352

[9] Sun, Yuqiang and Wu, Daoyuan and Xue, Yue and Liu, Han and Wang, Haijun and Xu, Zhengzi and Xie, Xiaofei and Liu, Yang, "GPTScan: Detecting Logic Vulnerabilities in Smart Contracts by Combining GPT with Program Analysis," Proceedings of the 46th IEEE/ACM International Conference on Software Engineering (ICSE), 2024. doi:10.1145/3597503.3639117

[10] Li, Haonan and Hao, Yu and Zhai, Yizhuo and Qian, Zhiyun, "Enhancing Static Analysis for Practical Bug Detection: An LLM-Integrated Approach," Proceedings of the ACM on Programming Languages (OOPSLA), 2024. doi:10.1145/3649828

[11] Li, Ziyang and Dutta, Saikat and Naik, Mayur, "LLM-Assisted Static Analysis for Detecting Security Vulnerabilities," International Conference on Learning Representations (ICLR), 2025. doi:10.48550/arXiv.2405.17238

[12] Guo, Jinyao and Wang, Chengpeng and Xu, Xiangzhe and Su, Zian and Zhang, Xiangyu, "RepoAudit: An Autonomous LLM-Agent for Repository-Level Code Auditing," International Conference on Machine Learning (ICML), 2025. https://arxiv.org/abs/2501.18160

[13] Chakraborty, Saikat and Krishna, Rahul and Ding, Yangruibo and Ray, Baishakhi, "Deep Learning Based Vulnerability Detection: Are We There Yet?," IEEE Transactions on Software Engineering, 48(9), pp. 3280–3296, 2022. doi:10.1109/TSE.2021.3087402

[14] Pearce, Hammond and Tan, Benjamin and Ahmad, Baleegh and Karri, Ramesh and Dolan-Gavitt, Brendan, "Examining Zero-Shot Vulnerability Repair with Large Language Models," 2023 IEEE Symposium on Security and Privacy (S&P), 2023. doi:10.1109/SP46215.2023.10179324

[15] Siddiq, Mohammed Latif and Santos, Joanna Cecilia da Silva and Devareddy, Sajith and Muller, Anna, "SALLM: Security Assessment of Generated Code," Proceedings of the 39th IEEE/ACM International Conference on Automated Software Engineering Workshops (ASEW '24), 2024. doi:10.1145/3691621.3694934

[16] Murali, Aniruddhan and Mathews, Noble Saji and Alfadel, Mahmoud and Nagappan, Meiyappan and Xu, Meng, "FuzzSlice: Pruning False Positives in Static Analysis Warnings Through Function-Level Fuzzing," Proceedings of the 46th IEEE/ACM International Conference on Software Engineering (ICSE), 2024. doi:10.1145/3597503.3623321

[17] Liu, Puzhuo and Sun, Chengnian and Zheng, Yaowen and Feng, Xuan and Qin, Chuan and Wang, Yuncheng and Xu, Zhenyang and Li, Zhi and Di, Peng and Jiang, Yu and Sun, Limin, "LLM-Powered Static Binary Taint Analysis," ACM Transactions on Software Engineering and Methodology, 2025. doi:10.1145/3711816
