# Phase 6 Step 9 — Final Novelty Audit

**Project:** *Evidence-Grounded Verification for Reducing False Positives in LLM-Based Software Vulnerability Detection*  
**Baseline:** `d96a410` (`main`), `coordinator/verifier_v2_5/` (`f475803`)

## 1. Established Research Area
Hybrid neuro-symbolic vulnerability detection—combining Large Language Model (LLM) semantic reasoning with deterministic static or dynamic program analysis to suppress false positives—is an **established** research area (2023–2025), grounded in earlier static taint analysis [Livshits & Lam 2005], Code Property Graphs [Yamaguchi et al. 2014], and empirical SAST usability studies [Johnson et al. 2013].

## 2. Closest Related Systems
- **GPTScan** (Sun et al., ICSE 2024, `10.1145/3597503.3639117`): Pairs GPT logic-vulnerability matching with static AST/reachability confirmation in Solidity smart contracts.
- **LLift** (Li et al., OOPSLA 2024, `10.1145/3649828`): Integrates GPT-4 post-constraint path guidance with static analysis to prune UBI false positives in the Linux kernel.
- **IRIS** (Li et al., ICLR 2025, `10.48550/arXiv.2405.17238`): Uses LLMs to infer project-specific taint specifications that drive whole-program CodeQL queries in Java repositories.
- **RepoAudit** (Guo et al., ICML 2025, `arXiv:2501.18160`): Multi-agent neuro-symbolic auditor (`tree-sitter` *Initiator* + demand-driven *Explorer* + *Validator*) for multi-file repositories.
- **LATTE** (Liu et al., TOSEM 2025, `10.1145/3711816`): Static binary slicing paired with LLM-driven taint reasoning.
- **FuzzSlice** (Murali et al., ICSE 2024, `10.1145/3597503.3623321`): Function-level fuzzing to prune static analysis false positives in C.
- **SALLM** (Siddiq et al., ASEW 2024, `10.1145/3691621.3694934`): Security benchmarking of LLM-generated Python code with CodeQL.
- **SecLLMHolmes** (Ullah et al., IEEE S&P 2024, `10.1109/SP54263.2024.00210`): Diagnostic benchmark proving LLMs suffer high FPR on clean/patched code and unfaithful reasoning.

## 3. What Our System Shares With Prior Work
- Treating raw LLM vulnerability outputs as untrusted hypotheses requiring program-analysis corroboration (*GPTScan*, *RepoAudit*).
- Using AST sinks, safe-guard checks, and source-to-sink tracking to filter spurious alerts (*Livshits & Lam 2005*, *Yamaguchi et al. 2014*).
- Explicitly evaluating clean/benign controls to measure false-positive suppression (*SecLLMHolmes*).

## 4. What Is Adapted or Engineered Rather Than Novel
- Python `ast` + `esprima` sink/guard pattern rules and intra-procedural source-to-sink variable tracking (adapted SAST techniques).
- Category-matched `Bandit` corroboration with informational-rule filtering (`B101`, `B401`–`B408`, `B410`, `B603`).
- Workspace-bounded file/line validation and ES2020 fallback parsing (engineering implementation).

## 5. What Is Empirically Distinct in Our Evaluation
1. **Quantifying Multi-Agent False-Positive Amplification:** Controlled 3-trial comparisons showing unverified multi-agent review (`B_conventional_collab`) worsens clean-case FPR (`0.8958 -> 0.9375` in P3; `0.9167 -> 0.9583` in P4) and lowers F1 (`0.6911 -> 0.6390`; `0.7125 -> 0.6846`).
2. **Zero-LLM Deterministic Post-Hoc Gating on a Quantized 4B Local Model:** Evaluating frozen `verifier_v2_5` over `Qwen3.5-4B` (`Q4_K_M`) across `n = 40` (P3) and `n = 120` (P4) independent single-file cases (`p <= 1.45e-4` and `p <= 2.22e-16` on exact paired sign tests; `119/120` trial consistency).
3. **`n = 120` Component Ablation & Honest Null/Subgroup Reporting:** Quantifying that Bandit corroboration (`+0.0377` F1) and source-to-sink tracking (`+0.0490` F1) drive recall, `evidence_fallback` has `0.0000` delta on Phase 4, and `PyCQA/bandit` snippets (`n=12`, F1 `0.6296`) account for `19/25` pooled FNs vs. `n=108` application-suite cases (`F1 = 0.9667`).

## 6. Claims That Are Supported
- Conventional unverified multi-agent collaboration amplifies clean-case FPs in our `Qwen3.5-4B` single-file Python/JS evaluations.
- Frozen deterministic post-hoc verification (`verifier_v2_5`) significantly reduces clean-case FPR (`0.0000` P3, `0.0417` P4) and raises F1 (`0.9001` P3, `0.9227` P4) on those benchmarks.
- Source-to-sink tracking and guarded Bandit corroboration both contribute measurably to Phase 4 recall (`n = 120` ablation).

## 7. Claims That Must Be Weakened or Removed
- Any implication that combining LLMs with static verification is "first-of-its-kind" or conceptually new.
- Any claim of multi-file repository auditing, cross-model generalization, standalone SAST replacement, or production readiness.
- Any suggestion that `evidence_fallback` improved Phase 4 performance (it yielded `0.0000` delta in `phase4_ablation_results.json`).

## 8. Remaining Research Gaps
- Single local model (`Qwen3.5-4B Q4_K_M`); no second model family evaluated.
- Single-file `10–50` line snippet scope; no multi-file repository evaluation.
- Post-hoc recall ceiling (`3/9` FN cases missed because the LLM emitted `0` findings).
- Two unfixed JS clean-control FP rules (`startsWith`, `setTimeout`) and 5 unfixed verifier FN rules in frozen `v2.5`.

## 9. Final Defensible Contribution Statement
> *We present a frozen-verifier empirical study of deterministic, zero-LLM post-hoc evidence gating (AST sinks/guards, intra-procedural source-to-sink tracking, and guarded Bandit corroboration) applied to a quantized 4B local LLM (`Qwen3.5-4B` `Q4_K_M`) on 160 held-out single-file Python and JavaScript cases (`n = 40` Phase 3, `n = 120` Phase 4). We demonstrate that unverified multi-agent collaboration amplifies clean-case false positives (`0.9375–0.9583`), whereas deterministic evidence gating reduces clean-case FPR to `0.0000` (Phase 3) and `0.0417` (Phase 4) while isolating component contributions (`n = 120` ablation) and subgroup sensitivity (`n = 108` application suites vs. `n = 12` scanner-derived snippets).*
