# Limitations & Threats to Validity — Research Phase 1

1. **No Programmatic Antigravity API (Configuration B):**
   Antigravity cannot be invoked programmatically inside automated Python batch loops. Rather than simulating or replaying static/recorded Antigravity outputs as fresh measurements, Configuration B is explicitly marked `non_programmatic_interactive` and excluded from automated statistical aggregation.

2. **Two-Agent Collaboration Scope (Configs C & D):**
   Because Antigravity is not invoked programmatically in batch trials, Configurations C and D pair two independent `Qwen3.5-4B-Uncensored` passes (different temperatures/seeds/roles) plus deterministic tools (`Bandit` + AST/pattern checks in D). This isolates the **evidence-verification mechanism** as a clean paired variable, but does not measure cross-architecture (cloud + local) batch synergy.

3. **Dataset Size & Domain Scope (32 total / 26 eval):**
   While 26 held-out cases (16 vulnerable + 10 negative controls) provide a diverse Python benchmark across 10 CWE categories, 5 trials over 26 cases still yield relatively small sample counts per individual CWE category (`n=1–2` per category), so per-category statistical significance is not claimed.

4. **Deterministic Verifier Coverage:**
   `EvidenceVerifier` (`coordinator/verifier.py`) uses deterministic regex/AST patterns and `Bandit`. Novel or multi-file semantic vulnerabilities without matching deterministic rules may be classified as `inconclusive` rather than `confirmed`, which trades some recall for near-zero false positives.

5. **Thinking Mode Disabled for JSON Reliability:**
   `Qwen3.5-4B` defaults to `<think>` reasoning mode, which can exhaust short `max_tokens` budgets before emitting final JSON. Batch experiments use `enable_thinking=false` (`max_tokens=1024`) for consistent structured output.

6. **Semgrep Unavailable on Python 3.14 Windows:**
   `semgrep` fails to build `ruamel.yaml.clib` on Python 3.14 Windows (`ast.Str` removal); deterministic scanner corroboration in Phase 1 relies on `Bandit` (`1.9.4`) and `EvidenceVerifier` AST/pattern checks.
