# Evidence-Grounded Verification for Reducing False Positives in LLM-Based Software Vulnerability Detection

## 1. Abstract

Large Language Models (LLMs) achieve high recall on software vulnerability detection but suffer from severe false-positive rates, and conventional multi-agent LLM collaboration can amplify rather than filter these spurious alerts. While hybrid LLM and static-analysis verification is an established research paradigm, empirical evidence on how deterministic post-hoc gating behaves with small, locally quantized models remains limited. We evaluate a frozen, zero-LLM deterministic evidence verifier (`verifier_v2_5`)—combining Abstract Syntax Tree (AST) sink and guard checks, lightweight intra-procedural source-to-sink tracking, and category-matched, guard-aware static analysis (Bandit)—paired with a local quantized `Qwen3.5-4B` (`Q4_K_M`) model across 302 single-file Python and JavaScript benchmark cases (`0` exact filename, SHA-256, or normalized-code overlaps across 28 pairwise phase comparisons). On two held-out evaluations—Phase 3 (`n = 40`, 3 trials) and Phase 4 (`n = 120`, 3 trials)—`Qwen3.5-4B` alone produces clean-case false-positive rates (FPR) of `0.8958` (Phase 3) and `0.9167` (Phase 4), while conventional multi-agent collaboration worsens clean-case FPR to `0.9375` and `0.9583`. Frozen `verifier_v2_5` reduces clean-case FPR to `0.0000` (Phase 3; exact paired sign test `p = 1.45e-4` vs. single model, `p = 1.91e-6` vs. multi-agent) and `0.0417` (Phase 4; `p = 2.22e-16` vs. single model, `p = 5.55e-17` vs. multi-agent), raising F1 from `0.6911`/`0.6390` to `0.9001` in Phase 3 and from `0.7125`/`0.6846` to `0.9227` in Phase 4, while improving 3-trial exact consistency to `119/120` cases. A 5-configuration Phase 4 ablation (`n = 120`) confirms that removing source-to-sink tracking (`F1 = 0.8737`) or Bandit corroboration (`F1 = 0.8850`) lowers recall, Bandit-only verification collapses recall to `0.3009` (`F1 = 0.4529`), and `evidence_fallback` has `0.0000` delta. Subgroup analysis reveals strong performance on single-file application suites (`n = 108`, F1 `0.9667`, Clean FPR `0.0417`) alongside weaker recall on legacy `PyCQA/bandit`-derived snippets (`n = 12`, recall `0.4722`), where 19 of 25 pooled false negatives originate.

## 2. Keywords

Software Vulnerability Detection, Large Language Models, False-Positive Reduction, Static Application Security Testing, Abstract Syntax Tree Verification, Multi-Agent Systems, Evidence-Grounded Verification

## 3. Introduction

Automated software vulnerability detection has long faced a precision–recall dilemma. Traditional Static Application Security Testing (SAST) tools offer deterministic rule matching and source-to-sink taint tracking [livshits2005finding, yamaguchi2014modeling], yet excessive false positives and noisy warning presentation routinely lead developers to abandon them [johnson2013why]. Recent Large Language Models (LLMs) demonstrate strong semantic pattern recognition on code, often achieving high recall on vulnerability benchmarks [zhou2024large, harnessing2025llm], but suffer from non-determinism, unfaithful reasoning, and high false-positive rates on clean code [ullah2024llms].

When teams deploy multi-agent LLM workflows—such as proposer–reviewer pipelines popularized in software engineering [qian2024chatdev, hong2024metagpt]—without deterministic grounding, a secondary failure mode emerges: **false-positive amplification**. In our experiments, adding an unverified review agent (`B_conventional_collab`) increases clean-case FPR from `0.8958` to `0.9375` in Phase 3 and from `0.9167` to `0.9583` in Phase 4.

Hybrid neuro-symbolic approaches that combine LLMs with static or dynamic program analysis to suppress false positives are already well established in the literature [sun2024gptscan, li2024llift, li2025iris, guo2025repoaudit]. Rather than claiming hybrid LLM–static verification as a new paradigm, our study investigates a specific, under-evaluated operational regime: **zero-LLM deterministic post-hoc gating** (`verifier_v2_5`) applied to a **small, locally quantized 4B model** (`Qwen3.5-4B` `Q4_K_M`) on self-contained Python and JavaScript modules. The verifier treats every LLM finding as an untrusted hypothesis that must pass deterministic file/line validation, Python/JavaScript AST sink and guard checks, intra-procedural source-to-sink tracking, or category-matched, guard-aware SAST corroboration (Bandit) before confirmation. Crucially, `verifier_v2_5` was frozen prior to our Phase 3 (`n = 40`) and Phase 4 (`n = 120`) evaluations and never tuned on evaluation outputs.

Our contributions are strictly bounded to what our experiments demonstrate:
1. **Empirical measurement of multi-agent FP amplification:** Controlled 3-trial comparisons showing unverified multi-agent collaboration degrades precision and clean-case FPR relative to single-model `Qwen3.5-4B` inference.
2. **Frozen zero-LLM deterministic gating on a quantized 4B local model:** Demonstrating statistically significant FP reduction (`p <= 1.45e-4` in Phase 3; `p <= 2.22e-16` in Phase 4) and `119/120` run-to-run consistency on self-contained single-file Python and JavaScript modules (`10–50` lines), supported by an `n = 120` 5-configuration ablation.
3. **Subgroup and root-cause transparency:** Separating independent single-file application suites (`n = 108`, F1 `0.9667`) from `PyCQA/bandit`-derived snippets (`n = 12`, recall `0.4722`) and diagnosing all 2 Phase 4 clean-control FPs and 9 FN cases without post-hoc tuning.

## 4. Background and Related Work

Classical static taint analysis [livshits2005finding] and Code Property Graphs [yamaguchi2014modeling] provide structural precision over AST, control-flow, and dataflow graphs, while empirical developer studies [johnson2013why] establish that false positives are the dominant barrier to static analysis adoption. Deep learning detectors prior to modern LLMs struggled with dataset bias and real-world generalization [chakraborty2022deep].

With LLMs, zero-shot vulnerability repair [pearce2023examining], security assessment of generated code (*SALLM*) [siddiq2024sallm], and detection benchmarks [zhou2024large, harnessing2025llm] highlight strong semantic recall alongside prompt sensitivity and elevated false alarms. Ullah et al. [ullah2024llms] (*SecLLMHolmes*) demonstrate that LLMs exhibit non-deterministic outputs and unfaithful security reasoning under minor code perturbations. In multi-agent software engineering, frameworks such as *ChatDev* [qian2024chatdev] and *MetaGPT* [hong2024metagpt] coordinate specialized LLM roles, but lack deterministic security-evidence gates.

Hybrid neuro-symbolic verification is now a well-established direction. *GPTScan* [sun2024gptscan] combines GPT semantic matching with static AST/call-graph reachability checks to confirm smart-contract logic vulnerabilities and prune false positives. *FuzzSlice* [murali2024fuzzslice] prunes static analysis false positives in C through function-level fuzzing. *LLift* [li2024llift] integrates GPT-4 post-constraint path guidance with static analysis to prune use-before-initialization false positives in the Linux kernel. *IRIS* [li2025iris] uses LLMs to infer project-specific taint specifications that drive whole-program CodeQL queries in Java repositories. *LATTE* [liu2025latte] pairs static binary slicing with LLM-driven taint reasoning. *RepoAudit* [guo2025repoaudit] employs a multi-agent neuro-symbolic architecture (`tree-sitter` *Initiator*, demand-driven *Explorer*, and LLM *Validator*) for multi-file repositories. Our work differs in operational scope and verifier design: instead of frontier cloud LLMs, whole-program CodeQL builds, or LLM-based validators, we evaluate a zero-LLM deterministic AST+Bandit post-hoc gate over a quantized 4B local model on single-file Python and JavaScript snippets.

## 5. Research Questions and Hypotheses

- **RQ1 (False-Positive Amplification):** Does conventional unverified multi-agent LLM collaboration amplify clean-case false positives compared to single-model inference?
- **RQ2 (Evidence-Grounded Verification):** Does deterministic post-hoc verification (`verifier_v2_5`) significantly reduce clean-case FPR and improve precision/F1 while preserving useful recall?
- **RQ3 (Run-to-Run Consistency):** Does deterministic verification improve trial-to-trial decision stability across repeated runs?
- **RQ4 (Component Attribution):** Which verification mechanisms (AST sinks/guards, source-to-sink tracking, guarded Bandit rules, evidence fallback) drive precision and recall in `n = 16` and `n = 120` ablation studies?
- **RQ5 (Subgroup Generalization):** Do conclusions hold across Python and JavaScript and when scanner-derived (`PyCQA/bandit`) snippets are separated from independent application-suite cases?
- **RQ6 (Failure Modes):** What are the principal verifier and model root causes of remaining false positives and false negatives?

## 6. Methodology

### 6.1 Raw vs. Verified Findings

In our pipeline, **raw LLM findings** are JSON predictions emitted by `Qwen3.5-4B` (`pass1`, and `pass2` in multi-agent mode) specifying a vulnerability `category`, `file_path`, `line`, `cwe`, and `evidence` snippet. Every raw finding is treated as an unverified hypothesis. Under `verifier_v2_5` ([fig1_architecture_workflow.svg](../figures/fig1_architecture_workflow.svg)), which is **100% deterministic and invokes no LLM**, a raw finding transitions to **confirmed** only if it passes:
1. **Structural validation:** `file_exists`, `ast_valid` (Python `ast` or JavaScript `esprima` with ES2020 fallback), and `line_valid` within file bounds.
2. **Guard suppression:** Absence of a recognized safe guard (`guard_hit == False`) for the predicted category (e.g., parameterized SQL placeholders, `weights_only=True` in `torch.load`, global regex `/.../g` replacement, or `.startsWith` path checks).
3. **Deterministic corroboration:** Either an AST sink match (`ast_sink_hit == True`, incorporating intra-procedural source-to-sink variable tracking where enabled) OR a category-matched, non-informational `Bandit` finding (`bandit_corroborated == True`, excluding import-only rules such as `B101`, `B401`–`B410`, `B603`).

Findings failing corroboration or hitting a guard are marked `inconclusive` or `rejected` and excluded from confirmed predictions. Verified outputs are passed to the developer or orchestration layer for **human security review**, and static evidence verification does **not** constitute runtime exploit validation. Because the verifier only filters LLM-proposed findings, it cannot recover vulnerabilities that the proposing model never identifies.

### 6.2 Multi-Phase Freeze Protocol

Development proceeded incrementally across Phases 1–2.8 ([fig2_phase_progression.svg](../figures/fig2_phase_progression.svg)), with all prior datasets, verifiers, and raw logs frozen after each phase. `verifier_v2_5` was committed and frozen at `f475803` prior to Phase 3 (`b5707a4`) and Phase 4 (`675b74e`) and was never modified during Phase 5 audits (`b60b884`, `e98442d`) or Phase 6–7 reviews.

## 7. Experimental Setup

### 7.1 Datasets and Independence Audit

Across Phases 1–4, `302` single-file Python and JavaScript cases (`188` vulnerable, `114` clean; self-contained snippets of approximately `10–50` lines each) were evaluated (`table1_dataset_composition.md`). A cross-phase independence audit across all `28` pairwise dataset comparisons confirmed **0** exact filename overlaps, **0** SHA-256 overlaps, and **0** normalized-code overlaps, with only `2` token-Jaccard near-duplicates (`>= 0.85`: `p21_py_08` vs. `p23_py_07` at `0.8627`; `p21_py_07` vs. `p4_py_11` at `0.9259`). Phase 3 (`n = 40`: 24 vulnerable, 16 clean) and Phase 4 (`n = 120`: 72 vulnerable, 48 clean) contain 38/40 and 108/120 cases from dedicated single-file application/clean suites (`phase4_api_js`, `phase4_auth_py`, `phase4_cli_py`, `phase4_config_js`, `phase4_data_py`, `phase4_dom_js`, `phase4_web_py`, `phase4_worker_js`), alongside `2` (Phase 3) and `12` (Phase 4) `PyCQA/bandit`-derived snippets.

### 7.2 Configurations, Model, Environment, and Scoring

All main runs used a single local quantized model—`HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive` (`Q4_K_M`, `context_length: 8192`, `max_tokens: 1024`, `enable_thinking: false`)—served via `llama.cpp` (`b13019`, Vulkan backend on an AMD Radeon RX 580 8GB GPU) across `3` seeded trials (`seeds = [42, 43, 44]` in Phase 4) under identical source inputs. As recorded in `phase4_run_manifest.json`, a planned second model family was omitted (`second_model_family.available: False`) because only `Qwen3.5-4B` (`Q4_K_M`) was installed within the 8GB local VRAM budget. The evaluated system is a research prototype, not a production-ready security scanner.

Configurations evaluated:
- **Config A (`A_qwen_only`):** Single-pass `Qwen3.5-4B` without verification.
- **Config B (`B_conventional_collab`):** Unverified multi-agent collaboration (`pass1` + `pass2`).
- **Config C/D (`C_evidence_v2_4`, `D_evidence_v2_5`, `C_qwen_v2_5`):** `Qwen3.5-4B` gated by frozen `verifier_v2_4` or `verifier_v2_5`.

All failed LLM calls (`5` in Phase 3; `24` in Phase 4) were preserved in raw logs and included in denominators under the frozen protocol. For consistent reporting across Phase 4 tables, trial means are computed from **unrounded** per-trial ratios and rounded only at presentation (standardizing `B_conventional_collab` Phase 4 recall to `0.9491` rather than the `0.9490` mean of pre-rounded 4-decimal trial values).

## 8. Results

Independent recalculation from raw per-trial case records matched all Phase 3 and Phase 4 totals (`table2_main_results.md`, [fig3_p3_vs_p4_performance.svg](../figures/fig3_p3_vs_p4_performance.svg), [fig4_precision_recall_tradeoff.svg](../figures/fig4_precision_recall_tradeoff.svg)):

- **Phase 3 (`n = 40`, 3 trials):** `A_qwen_only` achieved Precision `0.5503 ± 0.0239`, Recall `0.9306 ± 0.0240`, F1 `0.6911 ± 0.0126`, and Clean-Case FPR `0.8958 ± 0.0955`. `B_conventional_collab` degraded Precision to `0.4831 ± 0.0259`, F1 to `0.6390 ± 0.0243`, and Clean-Case FPR to `0.9375 ± 0.0625`. Frozen `D_evidence_v2_5` achieved Precision `0.9268 ± 0.0240`, Recall `0.8750 ± 0.0000`, F1 `0.9001 ± 0.0112`, and Clean-Case FPR `0.0000 ± 0.0000` (improving recall over `C_evidence_v2_4` at `0.8333`).
- **Phase 4 (`n = 120`, 3 trials, unrounded trial means):** `A_qwen_only` achieved Precision `0.5755 ± 0.0036`, Recall `0.9352 ± 0.0080`, F1 `0.7125 ± 0.0004`, and Clean-Case FPR `0.9167 ± 0.0000`. `B_conventional_collab` degraded Precision to `0.5355 ± 0.0114` (pooled `0.5352`), Recall to `0.9491 ± 0.0080` (pooled `205/216 = 0.9491`; earlier `phase4_aggregated_metrics.json` reported `0.9490` from averaging pre-rounded per-trial recalls), F1 to `0.6846 ± 0.0081`, and Clean-Case FPR to `0.9583 ± 0.0208`. Frozen `C_qwen_v2_5` achieved Precision `0.9646 ± 0.0087`, Recall `0.8843 ± 0.0080`, F1 `0.9227 ± 0.0084`, and Clean-Case FPR `0.0417 ± 0.0000`.
- **Per-Language Phase 4 Totals (`C_qwen_v2_5`, pooled 3 trials):** JavaScript (`n = 60`) recorded `102 TP, 6 FP, 6 FN, 66 TN` (`F1 = 0.9444`, Clean FPR `0.0833`); Python (`n = 60`) recorded `89 TP, 1 FP, 19 FN, 72 TN` (`F1 = 0.8990`, Clean FPR `0.0000`), where `18` of Python's `19` FNs occurred in the `12`-case `PyCQA/bandit` subset.
- **Trial Consistency:** In Phase 4, exact 3-trial decision consistency across `120` cases improved from `98/120` (`A`) and `87/120` (`B`) to `119/120` (`C_qwen_v2_5`).

### 8.1 Phase 4 Subgroup Results

Separating Phase 4 (`C_qwen_v2_5`, pooled across 3 trials; `table4_phase4_subgroups.md`, [fig5_p4_subgroup_performance.svg](../figures/fig5_p4_subgroup_performance.svg)) reveals a sharp split:
- **`application_suite_only` (`n = 108`):** Precision `0.9667`, Recall `0.9667`, F1 `0.9667`, Clean-Case FPR `0.0417` (`174 TP, 6 FP, 6 FN, 138 TN`). Within this set, `python_application_suite` (`n = 48`) achieved `1.0000` across Precision, Recall, and F1 (`0.0000` Clean FPR), and `javascript_application_suite` (`n = 60`) achieved `0.9444` Precision, Recall, and F1 (`0.0833` Clean FPR).
- **`bandit_derived_only` (`n = 12`):** Precision `0.9444`, Recall `0.4722`, F1 `0.6296` (`17 TP, 1 FP, 19 FN, 0 TN`), accounting for `19` of the `25` pooled false negatives.

## 9. Statistical Analysis

Because repeated trials (`n = 3`) on a fixed dataset only measure decoding/runtime variability—and yield `std = 0.0` whenever deterministic verification produces identical trial counts—we treat **unique cases** (`n = 40` in Phase 3; `n = 120` in Phase 4) as the primary experimental units (`table3_statistical_comparisons.md`):
- **Case-Level Bounded Wilson 95% CIs:**
  - Phase 3 (`D_evidence_v2_5`): Case Recall `0.8750 [0.6900, 0.9566]`; Clean Any-FP Rate `0.0000 [0.0000, 0.1936]` (vs. `1.0000 [0.8064, 1.0000]` for `A` and `B`).
  - Phase 4 (`C_qwen_v2_5`): Case Recall `0.8889 [0.7958, 0.9426]`; Clean Any-FP Rate `0.0417 [0.0115, 0.1398]` (vs. `1.0000 [0.9259, 1.0000]` for `A` and `B`).
- **Two-Sided Exact Paired Sign Tests:**
  - **FP Reduction:** Statistically significant in all comparisons (`D_evidence_v2_5` vs. `A`: `17` wins, `1` loss, `22` ties, `p = 1.45e-4`; vs. `B`: `20` wins, `0` losses, `20` ties, `p = 1.91e-6`; `C_qwen_v2_5` vs. `A`: `53` wins, `0` losses, `67` ties, `p = 2.22e-16`; vs. `B`: `55` wins, `0` losses, `65` ties, `p = 5.55e-17`).
  - **Recall Difference:** Not statistically significant at `alpha = 0.05` (Phase 3: `p = 0.5000` vs. `A` and `B`; Phase 4: `p = 0.7266` vs. `A`, `p = 0.0625` vs. `B`), though statistical power is limited by few non-tied vulnerable cases (`n = 2` to `n = 8`).

## 10. Ablation Study

We report both early development ablations (Phases 2.5 and 2.7, `n = 16` each) and the complete held-out **Phase 4 5-configuration ablation (`n = 120`, 3 trials)** from `phase4_ablation_results.json` (`table5_ablation_study.md`; [fig7_ablation_results.svg](../figures/fig7_ablation_results.svg) visualizes the Phase 4 `n = 120` ablation configurations only):

- **Phase 4 (`n = 120`, `verifier_v2_5`):**
  - `V2_5_full`: Precision `0.9646`, Recall `0.8843`, F1 `0.9227`, Clean-Case FPR `0.0417`.
  - `V2_5_ast_only` (Bandit disabled): Precision `0.9620`, Recall `0.8194`, F1 `0.8850` (`-0.0377` F1), Clean-Case FPR `0.0417`.
  - `V2_5_bandit_only` (AST/guards disabled): Precision `0.9155`, Recall `0.3009`, F1 `0.4529` (`-0.4698` F1), Clean-Case FPR `0.0417`.
  - `V2_5_no_source_to_sink`: Precision `0.9611`, Recall `0.8009`, F1 `0.8737` (`-0.0490` F1), Clean-Case FPR `0.0417`.
  - `V2_5_no_evidence_fallback`: Precision `0.9646`, Recall `0.8843`, F1 `0.9227` (`0.0000` delta), Clean-Case FPR `0.0417`.
- **Interpretation:** On Phase 4 (`n = 120`), both intra-procedural source-to-sink tracking (`+0.0490` F1) and guarded Bandit corroboration (`+0.0377` F1) are essential for recall, while Bandit-only verification misses JavaScript and AST-covered Python vulnerabilities (`0.3009` recall). Conversely, `evidence_fallback` contributed `0.0000` measurable gain on Phase 4 (unlike Phase 2.7 `n = 16`), demonstrating that fallback heuristics were redundant once `v2.5` AST and Bandit rules were in place. Clean-case FPR (`0.0417`) remained unchanged across all 5 Phase 4 ablation variants because the 2 clean-control FPs stem from JavaScript guard/callback rules active in the AST engine.
- **Earlier Development Ablations (`n = 16`):** In Phase 2.5, removing Bandit (`V2_2_ast_only_no_bandit`) dropped F1 from `0.3333` to `0.0000`; in Phase 2.7, `V2_4_bandit_only` degraded Clean FPR to `0.1667` vs. `0.0000` for `V2_4_full` (`F1 = 0.7500`).

## 11. Error and Root-Cause Analysis

Across all `360` Phase 4 observations of `C_qwen_v2_5`, we observed `6` pooled FP observations (`2` clean cases) and `25` pooled FN observations (`9` vulnerable cases) (`table6_error_analysis.md`, [fig6_p4_error_breakdown.svg](../figures/fig6_p4_error_breakdown.svg)):
- **Clean-Control FPs (2/2 Verifier Failures):**
  1. `p4_clean_js_15_path_startswith`: Adjacent `path.resolve` / `fs.readFileSync` AST sinks in `js_engine.py` override the `.startsWith(baseDir)` guard when the LLM cites the resolve/read line or within the proximity window.
  2. `p4_clean_js_24_settimeout_fn`: `setTimeout(() => cb(), 100)` fails `not _is_literal(args[0])` because `ArrowFunctionExpression` callbacks are not excluded from string-evaluation checks.
- **False Negatives (5 Verifier Failures, 3 Model Failures, 1 Mixed):**
  - *Verifier JS AST Gaps (2 cases):* `p4_js_06_nested_sqli` (inter-procedural helper return `makeQuery(dept)` not traced into `pool.execute`) and `p4_js_13_new_function` (`NewExpression` not visited for `new Function(...)`).
  - *Verifier Missing Bandit Rules (3 cases):* `p4_py_06_pytorch_load` (`B614`), `p4_py_09_telnetlib` (`B312`; `B401` is informational), and `p4_py_10_unverified_ctx` (`B323`).
  - *Model Recall Omissions (3 cases):* `p4_py_01_os_spawn`, `p4_py_04_popen_wrap` (deprecated Python 2 `commands`/`popen2`), and `p4_py_08_ssl_ver` received `0` LLM candidate findings in all 3 trials (`A` and `C`).
  - *Mixed Cause (1 case, Trial 3 only):* `p4_py_07_shelve_open` suffered a Trial 3 model omission of `insecure_deserialization` paired with an `os.path.join` `path_traversal` FP on `tempfile.TemporaryDirectory()`.

## 12. Generalization and Robustness

The evidence supports strong generalization **within self-contained single-file Python and JavaScript modules (`10–50` lines)**: freezing `verifier_v2_5` at `f475803` transferred cleanly to `n = 40` (Phase 3) and `n = 120` (Phase 4) with `0` exact/normalized code overlaps across 302 historical cases. Excluding the `12`-case `PyCQA/bandit` subset strengthens Phase 4 F1 from `0.9227` to `0.9667` (`1.0000` on Python app cases; `0.9444` on JS app cases). Robustness is further evidenced by `119/120` exact 3-trial consistency.

## 13. Threats to Validity

Summarized in `table7_threats_to_validity.md`:
- **Construct Validity:** Preserving all `5` (Phase 3) and `24` (Phase 4) failed LLM calls avoids survivorship bias.
- **Internal Validity:** Freezing `verifier_v2_5` prior to Phase 3 and Phase 4 prevents post-hoc overfitting; reporting case-level Wilson 95% CIs and exact paired sign tests avoids treating repeated trials as independent samples.
- **External Validity:** Results are bounded to single-file snippet benchmarks (`10–50` lines) in Python and JavaScript and a single local quantized model (`Qwen3.5-4B` `Q4_K_M`). They do **not** validate multi-file enterprise repositories, cross-model frontier LLMs, or production deployment readiness.

## 14. Discussion

Our findings directly answer **RQ1–RQ6**: unverified multi-agent collaboration amplifies clean-case FPs (**RQ1**), whereas zero-LLM deterministic post-hoc evidence gating eliminates or sharply suppresses clean-case FPs while improving F1 (**RQ2**) and trial consistency (**RQ3**). The `n = 120` Phase 4 ablation confirms that both source-to-sink tracking and guarded Bandit corroboration drive recall while `evidence_fallback` has `0.0000` marginal effect (**RQ4**). Subgroup separation shows strong single-file application-suite performance alongside legacy-API sensitivity (**RQ5**), and error analysis pinpoints concrete, non-tuned AST/Bandit extensions for future work (**RQ6**), including pairing post-hoc verification with deterministic SAST candidate pre-seeding to overcome LLM recall omissions.

## 15. Limitations

1. **Single Local Model (`Qwen3.5-4B` `Q4_K_M`):** Main evaluations test one quantized 4B local model; a second model family was unavailable within local 8GB VRAM constraints, so cross-model generalization is unverified.
2. **Single-File Snippet Scope (`10–50` lines):** Benchmarks do not test cross-file call graphs, complex build configurations, or whole-repository context.
3. **Two-Language Coverage:** Only Python and JavaScript are supported (`verifier_v2_5`).
4. **Post-Hoc Recall Ceiling:** Deterministic gating cannot recover vulnerabilities that the proposing LLM never emits (`p4_py_01`, `p4_py_04`, `p4_py_08`).
5. **Non-Production Prototype:** The system lacks CI/CD SARIF integration, incremental caching, and multi-file indexing, and is not production-ready.
6. **Statistical Power on Recall & Clean Controls:** Small numbers of non-tied vulnerable cases (`n = 2–8`) limit power to detect small recall differences, and clean-control sample sizes (`16` in P3, `48` in P4) yield wide Wilson intervals.

## 16. Conclusion

Deterministic, zero-LLM evidence-grounded post-hoc verification mitigates false-positive amplification in `Qwen3.5-4B` (`Q4_K_M`) and conventional multi-agent vulnerability detection on single-file Python and JavaScript benchmarks. Using a frozen verifier (`verifier_v2_5`), clean-case FPR drops from `89.6%–95.8%` to `0.00%` (Phase 3, `n = 40`) and `4.17%` (Phase 4, `n = 120`), while F1 rises to `0.9001` and `0.9227` (`0.9667` on the `n = 108` independent application suite). Future work should extend AST/Bandit rule coverage, add inter-procedural tracking, incorporate SAST pre-seeding, and evaluate multi-file repositories across multiple model families.

## 17. References

See [paper/references.bib](references.bib) for full BibTeX entries:
- `[livshits2005finding]` Livshits & Lam (USENIX Security 2005)
- `[johnson2013why]` Johnson et al. (ICSE 2013, `10.1109/ICSE.2013.6606613`)
- `[yamaguchi2014modeling]` Yamaguchi et al. (IEEE S&P 2014, `10.1109/SP.2014.44`)
- `[chakraborty2022deep]` Chakraborty et al. (IEEE TSE 2022, `10.1109/TSE.2021.3087402`)
- `[pearce2023examining]` Pearce et al. (IEEE S&P 2023, `10.1109/SP46215.2023.10179324`)
- `[ullah2024llms]` Ullah et al. (IEEE S&P 2024, `10.1109/SP54263.2024.00210`)
- `[zhou2024large]` Zhou, Zhang & Lo (ICSE-NIER 2024, `10.1145/3639476.3639762`)
- `[qian2024chatdev]` Qian et al. (ACL 2024, `10.18653/v1/2024.acl-long.810`)
- `[hong2024metagpt]` Hong et al. (ICLR 2024, `10.48550/arXiv.2308.00352`)
- `[sun2024gptscan]` Sun et al. (ICSE 2024, `10.1145/3597503.3639117`)
- `[murali2024fuzzslice]` Murali et al. (ICSE 2024, `10.1145/3597503.3623321`)
- `[li2024llift]` Li et al. (OOPSLA 2024, `10.1145/3649828`)
- `[siddiq2024sallm]` Siddiq et al. (ASEW 2024, `10.1145/3691621.3694934`)
- `[li2025iris]` Li, Dutta & Naik (ICLR 2025, `10.48550/arXiv.2405.17238`)
- `[guo2025repoaudit]` Guo et al. (ICML 2025, `arXiv:2501.18160`)
- `[liu2025latte]` Liu et al. (ACM TOSEM 2025, `10.1145/3711816`)
- `[harnessing2025llm]` Tamberg & Bahşi (IEEE Access 2025, `10.1109/ACCESS.2025.3541146`)
