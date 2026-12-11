# Literature Review: Evidence-Grounded Verification for LLM Vulnerability Detection

## 1. Static Application Security Testing (SAST), Taint, and AST Analysis

Classical static application security testing (SAST) relies on program representations and dataflow analysis to detect security flaws without executing code. Livshits and Lam (2005) introduced context-sensitive points-to and specification-driven taint analysis for Java, demonstrating how source-to-sink specifications uncover SQL injection and XSS vulnerabilities while controlling false alarms. Yamaguchi et al. (2014) generalized AST, control-flow, and dataflow representations into Code Property Graphs (CPGs), enabling expressive graph traversals for pattern-based vulnerability discovery.

Despite these advances, developer adoption of SAST remains constrained by alert fatigue and false positives. Johnson et al. (2013) interviewed professional developers and identified excessive false positives, noisy warning presentation, and lack of actionable context as the primary barriers to static analysis adoption.

## 2. Deep Learning and LLM-Based Vulnerability Detection

Early deep learning vulnerability detectors struggled to generalize beyond benchmark artifacts. Chakraborty et al. (2022) showed that neural detectors trained on synthetic or imbalanced datasets often rely on spurious correlations and suffer severe performance drops on real-world code.

With the advent of Large Language Models (LLMs), zero-shot and prompt-based vulnerability detection gained rapid interest. Pearce et al. (2023) examined zero-shot LLM vulnerability repair, showing promise alongside sensitivity to prompt framing and context. Zhou et al. (2024) surveyed emerging LLM vulnerability detection capabilities and highlighted challenges in precision, context limits, and evaluation rigor. Crucially, Ullah et al. (2024) (*SecLLMHolmes*) demonstrated that even frontier LLMs exhibit non-determinism, unfaithful reasoning, and high sensitivity to superficial code perturbations when identifying security vulnerabilities. Empirical benchmarking studies (e.g., arXiv:2405.15614 / *IEEE Access* 2025) similarly report that while LLMs achieve high recall, they generate substantial false positives compared to deterministic analyzers.

## 3. Multi-Agent Software Engineering and False-Positive Amplification

Multi-agent LLM frameworks such as *MetaGPT* (Hong et al., 2024) and *ChatDev* (Qian et al., 2024) decompose software engineering tasks across specialized communicative roles (e.g., proposer, reviewer, tester). However, when applied to security auditing without deterministic grounding, multi-agent discussion can amplify rather than filter speculative alerts: in our Phase 3 and Phase 4 evaluations, conventional multi-agent collaboration (`B_conventional_collab`) increased clean-case FPR (`0.9375` in Phase 3; `0.9583` in Phase 4) relative to single-model inference (`0.8958` and `0.9167`).

## 4. Hybrid Neuro-Symbolic / LLM-Assisted Program Analysis

Recent work combines LLM semantic reasoning with formal static analysis to mitigate hallucinations. Most notably, *IRIS* (Li et al., ICLR 2025 / arXiv:2405.17238) uses LLMs to infer project-specific taint specifications (sources, sinks, and sanitizers) that feed into CodeQL static analysis, improving detection over standalone SAST.

## 5. How This Research Differs

Rather than replacing static analysis or relying on LLM-generated specifications to drive heavyweight whole-program CodeQL queries (as in *IRIS*), our architecture reverses the coupling for lightweight, single-pass auditing with small local models (`Qwen3.5-4B`):

1. **Post-hoc deterministic evidence gating:** LLM candidate findings are treated as untrusted hypotheses and must be corroborated by deterministic AST sink checks, source-to-sink/constant-guard verification, and category-matched, guard-aware SAST rules (`Bandit`) before confirmation.
2. **Explicit empirical proof of FP-amplification control:** Across 40-case (Phase 3) and 120-case (Phase 4) evaluations, deterministic verification reduces clean-case FPR from `89.6%–95.8%` down to `0.0%–4.17%` (`p <= 1.45e-4` and `p <= 2.22e-16`) while preserving high recall (`0.8750` and `0.8843`).
3. **Abalation-isolated component attribution:** Phases 2.5 and 2.7 isolate the exact precision and recall contributions of ES2020 fallback parsing, constant/guard suppression, source-to-sink tracking, and guarded Bandit corroboration.
