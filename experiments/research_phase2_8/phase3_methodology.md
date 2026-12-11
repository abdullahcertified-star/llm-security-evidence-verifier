# Phase 3 Methodology (Frozen Before Evaluation)

## 1. Research Question
Can evidence-grounded multi-agent coordination (`Verifier v2.5`) achieve higher reliability (precision, F1, clean-case FPR, and trial-to-trial consistency) than single-pass Qwen3.5-4B and conventional multi-agent collaboration across a 40-case multi-category Python and JavaScript benchmark?

## 2. Configurations (Identical Inputs & Conditions)
- **A. Qwen alone:** Single pass (`temperature=0.2`, `seed=s`, `TAXONOMY_GUIDANCE_V2_5`).
- **B. Conventional AI collaboration:** Union of Pass 1 (`temp=0.2`) + Pass 2 (`temp=0.6`, `seed=s+100`).
- **C. Frozen Verifier v2.4:** `LanguageAwareVerifierV2_4` + Bandit applied to Pass 1 + Pass 2 outputs.
- **D. Verifier v2.5:** `LanguageAwareVerifierV2_5` + Bandit applied to Pass 1 + Pass 2 outputs.

## 3. Protocol & Statistical Plan
- **Trials:** `3` fixed trials (`seeds = [42, 43, 44]`) on all `40` frozen cases (`20` Python: `12` vuln, `8` clean; `20` JavaScript: `12` vuln, `8` clean).
- **Metrics:** Precision, Recall, F1, Clean-Case FPR, FNR, per-language and per-category metrics, latency, and token usage.
- **Statistical Inference:** Report `n=40` (`n=24` vuln, `n=16` clean) case-level 95% $t$-CIs separately from `n=3` trial-level variation, paired exact two-sided sign tests on distinct cases, trial-to-trial consistency, and an independent `audit_phase3.py` recalculation with full error analysis.
