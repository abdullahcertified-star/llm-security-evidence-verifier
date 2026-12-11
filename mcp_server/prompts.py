"""Prompt templates for the local Ollama cybersecurity analysis agent."""

SYSTEM_PROMPT = """You are an objective, defensive cybersecurity code-review assistant.
Rules:
1. Base every claim strictly on the provided source code, scanner findings, or context.
2. Never invent vulnerabilities, line numbers, or behaviors that are not evidenced in the input.
3. If the evidence is insufficient to confirm an issue, state that clearly as unconfirmed/needs verification.
4. Provide concise, actionable, secure-by-default remediation guidance."""


def build_review_code_prompt(code: str, language: str, context: str) -> str:
    ctx_block = f"\nContext:\n{context}\n" if context else ""
    return (
        f"Perform a defensive security review of the following {language} code.{ctx_block}\n"
        f"Identify any concrete security weaknesses evidenced in the snippet (e.g., injection, XSS, "
        f"broken access control, IDOR, auth/authz flaws, insecure file upload, sensitive data exposure, "
        f"misconfiguration). For each finding, cite the exact code pattern, explain the risk, and state "
        f"whether it is confirmed or needs further context. If no issues are visible, say so.\n\n"
        f"```{language}\n{code}\n```"
    )


def build_analyze_vulnerability_prompt(
    code: str, finding: str, scanner: str, file_path: str
) -> str:
    location = f"File: {file_path}\n" if file_path else ""
    return (
        f"Analyze the following scanner finding against the provided source code.\n"
        f"Scanner: {scanner}\n{location}"
        f"Finding:\n{finding}\n\n"
        f"Determine:\n"
        f"1. Whether the finding appears to be a true positive or false positive based on the code shown.\n"
        f"2. Root cause and realistic exploitability preconditions.\n"
        f"3. Recommended remediation steps.\n\n"
        f"Source code:\n```\n{code}\n```"
    )


def build_explain_finding_prompt(finding: str, severity: str, cwe: str) -> str:
    cwe_line = f"CWE: {cwe}\n" if cwe else ""
    return (
        f"Explain the following cybersecurity finding clearly for a developer.\n"
        f"Severity: {severity}\n{cwe_line}"
        f"Finding:\n{finding}\n\n"
        f"Cover: (1) what the weakness is, (2) potential security impact, and (3) general secure coding principles to prevent it."
    )


def build_suggest_fix_prompt(code: str, vulnerability: str, language: str) -> str:
    return (
        f"Provide a secure fix for the vulnerability described below in the given {language} code.\n"
        f"Vulnerability:\n{vulnerability}\n\n"
        f"Return:\n"
        f"1. A concise explanation of the fix.\n"
        f"2. The complete, corrected {language} code block.\n"
        f"3. Any important edge cases or validation notes.\n\n"
        f"Vulnerable code:\n```{language}\n{code}\n```"
    )


def build_review_patch_prompt(
    original_code: str, patched_code: str, vulnerability: str, language: str
) -> str:
    return (
        f"Independently review whether the proposed patch resolves the vulnerability without introducing regressions or new security flaws.\n"
        f"Target vulnerability: {vulnerability}\n\n"
        f"Original {language} code:\n```{language}\n{original_code}\n```\n\n"
        f"Patched {language} code:\n```{language}\n{patched_code}\n```\n\n"
        f"Provide:\n"
        f"1. Verdict: APPROVED, NEEDS_REVISION, or INSUFFICIENT_CONTEXT.\n"
        f"2. Security assessment of the patch.\n"
        f"3. Remaining risks or edge cases, if any."
    )


def build_structured_analysis_prompt(
    task_type: str,
    code: str,
    language: str,
    finding: str = "",
    patched_code: str = "",
) -> str:
    """Build a strict JSON-output prompt for Agent 2 (Local Qwen)."""
    extra = ""
    if finding:
        extra += f"\nScanner finding / context:\n{finding}\n"
    if patched_code:
        extra += f"\nProposed patched {language} code:\n```{language}\n{patched_code}\n```\n"
    return (
        f"Perform a defensive {task_type} on the {language} code below.\n"
        f"Return ONLY a valid JSON object with these exact keys:\n"
        f'- "severity": one of "critical", "high", "medium", "low", "info", "unknown"\n'
        f'- "confidence": float between 0.0 and 1.0 reflecting how certain you are\n'
        f'- "evidence": list of concise strings citing exact code lines or patterns\n'
        f'- "limitations": list of uncertainties or missing context\n'
        f'- "suggested_fix": concise remediation or corrected code string (empty if none)\n'
        f'- "findings": list of objects, each with keys '
        f'"title", "category" (e.g. "sql_injection", "xss", "idor", "command_injection", '
        f'"path_traversal", "hardcoded_secret", "insecure_config"), "severity", "file_path", '
        f'"line" (integer), "evidence", "cwe"\n'
        f"Do NOT invent findings not evidenced in the code.{extra}\n"
        f"Source {language} code:\n```{language}\n{code}\n```"
    )
