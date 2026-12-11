# Phase 6 Step 4 — Research Gap Analysis

**Project:** *Evidence-Grounded Verification for Reducing False Positives in LLM-Based Software Vulnerability Detection*  
**Frozen Baseline:** `d96a410` (`main`), `coordinator/verifier_v2_5/` (frozen at `f475803`)

## 1. Answers to the Eight Gap-Analysis Questions

1. **What has already been solved by GPTScan, LLift, IRIS, RepoAudit, and related work?**
   - *GPTScan* (Sun et al., ICSE 2024, `10.1145/3597503.3639117`) demonstrated that pairing GPT semantic matching with deterministic static reachability/AST checks prunes LLM false positives in Solidity smart contracts.
   - *LLift* (Li et al., OOPSLA 2024, `10.1145/3649828`) integrated LLMs with static analysis (post-constraint path guidance) to prune use-before-initialization false positives in the Linux kernel.
   - *IRIS* (Li et al., ICLR 2025, `10.48550/arXiv.2405.17238`) used LLMs to infer taint specifications that drive whole-program CodeQL queries on Java repositories.
   - *RepoAudit* (Guo et al., ICML 2025, `arXiv:2501.18160`) built a compilation-free multi-agent neuro-symbolic auditor (`tree-sitter` + demand-driven *Explorer* + *Validator*) for multi-language repositories.
   - *FuzzSlice* (Murali et al., ICSE 2024, `10.1145/3597503.3623321`) and *LATTE* (Liu et al., TOSEM 2025, `10.1145/3711816`) addressed static-warning pruning via function-level fuzzing and LLM-driven binary taint analysis, respectively.
   - *SecLLMHolmes* (Ullah et al., IEEE S&P 2024, `10.1109/SP54263.2024.00210`) established that standalone LLMs suffer high FPR on clean/patched code and non-deterministic reasoning.

2. **Which capabilities of our verifier are already established in previous literature?**
   - Combining LLM vulnerability proposals with static AST/taint/reachability checks to filter false positives (*GPTScan*, *IRIS*, *RepoAudit*).
   - AST sink and guard matching and source-to-sink taint tracking (*Livshits & Lam 2005*, *Yamaguchi et al. 2014*).
   - Rule-based static scanning with Bandit and excluding informational imports.

3. **What specific technical differences exist between our implementation and these systems?**
   - Unlike *IRIS* (LLMs infer CodeQL taint specs for whole-program Java analysis) or *LLift* (LLMs prune static analyzer alerts), our pipeline treats a **small local 4B model** (`Qwen3.5-4B`) as an untrusted proposer and gates its alerts **post-hoc** using fast, deterministic Python/JS AST sink/guard checks plus category-matched Bandit corroboration.
   - Unlike *RepoAudit* (whose *Validator* relies on frontier LLM path-condition reasoning over multi-file repos), our verifier is **100% deterministic** at verification time (zero LLM calls in `verifier_v2_5`).
   - *Critical distinction:* These are architectural/scope differences, **not** automatic proof of superiority over CodeQL- or frontier-LLM-based systems.

4. **Does our local 4B model evaluation provide a meaningful research contribution?**
   - **Yes, as an empirical constraint-regime finding, not as a replacement for multi-model evaluation.** Demonstrating that a quantized 4B local model (`Q4_K_M`) running on consumer hardware (`AMD RX 580`) achieves `0.9646` precision and `0.9227` F1 (`0.9667` on `n=108` application-suite files) once gated by deterministic verification is practically relevant for privacy-preserving, offline, or resource-constrained environments—provided we do not claim cross-model generalization.

5. **Is our analysis of false-positive amplification in conventional multi-agent collaboration sufficiently distinct?**
   - **Yes.** While *ChatDev* (Qian et al., ACL 2024) and *MetaGPT* (Hong et al., ICLR 2024) popularized multi-agent collaboration for software engineering, our controlled 3-trial experiments show that adding an unverified review pass (`B_conventional_collab`) **worsens** clean-case FPR (`0.8958 -> 0.9375` in Phase 3; `0.9167 -> 0.9583` in Phase 4) and degrades F1 (`0.6911 -> 0.6390`; `0.7125 -> 0.6846`). Quantifying this multi-agent FP-amplification failure mode and its elimination via deterministic gating is a clear, defensible empirical contribution.

6. **Does our Phase 4 component ablation provide meaningful experimental evidence?**
   - **Yes — and it is currently underutilized.** [phase4_ablation_results.json](experiments/research_phase4/phase4_ablation_results.json) evaluates 5 configurations across all `120` cases (`V2_5_full` F1 `0.9227`, `V2_5_ast_only` `0.8850`, `V2_5_bandit_only` `0.4529`, `V2_5_no_source_to_sink` `0.8737`, `V2_5_no_evidence_fallback` `0.9227`). Integrating this `n=120` ablation into the manuscript is far stronger than relying only on the `n=16` Phase 2.5/2.7 ablations. Note also that `V2_5_no_evidence_fallback` equals `V2_5_full` (`0.9227`), showing evidence-fallback contributed `0.0000` delta on Phase 4—an honest negative/null ablation result that must be reported transparently.

7. **Can our results support a defensible research contribution?**
   - **Yes, conditionally**, as an **empirical software engineering and lightweight neuro-symbolic gating study** scoped to single-file Python/JavaScript modules and local `Qwen3.5-4B`, provided: (a) Phase 4 `n=120` ablations are integrated, (b) prior hybrid verifiers (*GPTScan*, *LLift*, *IRIS*, *RepoAudit*) are accurately credited, and (c) single-model and single-file limitations are framed prominently rather than buried.

8. **Which novelty claims must be removed or weakened?**
   - Remove or weaken any phrasing implying: (a) that post-hoc static verification of LLM alerts is "novel in concept" (*GPTScan*, *IRIS*, *RepoAudit* already establish LLM+static verification), (b) that `evidence_fallback` in `v2.5` improved Phase 4 performance (it had `0.0000` effect in `phase4_ablation_results.json`), (c) that results generalize to multi-file repositories, production systems, or other LLM families.

## 2. Six-Category Classification

| Category | Items in This Project |
| --- | --- |
| **Established prior work** | Hybrid LLM + static verification (*GPTScan*, *LLift*, *IRIS*, *RepoAudit*); LLM high-FPR / unfaithful reasoning (*SecLLMHolmes*); AST/taint analysis (*Livshits & Lam 2005*, *Yamaguchi et al. 2014*); multi-agent SE (*ChatDev*, *MetaGPT*). |
| **Adapted techniques** | Python `ast` + `esprima` sink/guard rules; lightweight intra-procedural source-to-sink tracking; category-mapped `Bandit` corroboration. |
| **Engineering contributions** | Workspace-bounded file/line resolution; ES2020 JS fallback parsing; informational Bandit rule filtering (`B101`, `B401`–`B410`, `B603`); deterministic `verifier_v2_5` pipeline. |
| **Experimental contributions** | 302-case cross-phase independence audit (`0` overlaps); frozen-verifier `n=40` & `n=120` evaluations; `n=120` 5-config Phase 4 ablation; `n=108` vs. `n=12` subgroup separation; full 11-case Phase 4 error taxonomy. |
| **Potentially novel contributions** | Empirical isolation of **multi-agent false-positive amplification** (`B_conventional_collab` raising clean FPR to `0.9375–0.9583`) and its suppression via **zero-LLM deterministic post-hoc gating** on a quantized 4B local model. |
| **Unsupported claims** | Multi-file repository auditing; cross-model / frontier-LLM generalization; production deployment readiness; replacing standalone SAST; "first-of-its-kind" priority. |
