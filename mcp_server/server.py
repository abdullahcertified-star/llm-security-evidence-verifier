"""MCP server bridging Google Antigravity to the local Ollama cybersecurity model."""

from __future__ import annotations

import json
import re

from mcp.server.fastmcp import FastMCP
from pydantic import ValidationError

from coordinator.schema import AgentResponse
from .config import Settings, configure_logging
from .llm_client import LLMClientError, create_llm_client
from .prompts import (
    SYSTEM_PROMPT,
    build_analyze_vulnerability_prompt,
    build_explain_finding_prompt,
    build_review_code_prompt,
    build_review_patch_prompt,
    build_structured_analysis_prompt,
    build_suggest_fix_prompt,
)

settings = Settings.from_env()
logger = configure_logging()
llm_client = create_llm_client(settings=settings, logger=logger)

mcp = FastMCP("cybersecurity-agent")

_LANG_RE = re.compile(r"^[a-zA-Z0-9_+#.-]{1,32}$")
_MODEL_RE = re.compile(r"^[a-zA-Z0-9._:/-]{1,128}$")
_VALID_SEVERITIES = {"critical", "high", "medium", "low", "info", "unknown"}


def _validate_non_empty(value: str, field_name: str, max_chars: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"'{field_name}' must be a string.")
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"'{field_name}' must not be empty.")
    if len(cleaned) > max_chars:
        raise ValueError(
            f"'{field_name}' exceeds maximum length ({len(cleaned)} > {max_chars} chars)."
        )
    return cleaned


def _validate_optional(value: str, field_name: str, max_chars: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"'{field_name}' must be a string.")
    cleaned = value.strip()
    if len(cleaned) > max_chars:
        raise ValueError(
            f"'{field_name}' exceeds maximum length ({len(cleaned)} > {max_chars} chars)."
        )
    return cleaned


def _validate_language(language: str) -> str:
    cleaned = _validate_non_empty(language, "language", 32).lower()
    if not _LANG_RE.match(cleaned):
        raise ValueError(f"Invalid language identifier: '{language}'.")
    return cleaned


async def _run_model(tool_name: str, prompt: str) -> str:
    try:
        return await llm_client.chat(SYSTEM_PROMPT, prompt)
    except LLMClientError as exc:
        logger.warning("Tool '%s' failed with LLMClientError: %s", tool_name, exc)
        return f"[ERROR] {exc}"
    except Exception as exc:  # pragma: no cover - defensive boundary
        logger.exception("Unexpected error in tool '%s'", tool_name)
        return f"[ERROR] Unexpected internal error in {tool_name}: {exc}"


@mcp.tool()
async def review_code(code: str, language: str = "python", context: str = "") -> str:
    """Review source code for concrete security weaknesses using the local Ollama model.

    Args:
        code: Source code snippet or file contents to inspect (required, max 32000 chars).
        language: Programming language name (e.g., 'python', 'javascript', 'sql').
        context: Optional application context (e.g., 'Flask API endpoint', 'auth middleware').
    """
    try:
        clean_code = _validate_non_empty(code, "code", settings.max_code_chars)
        clean_lang = _validate_language(language)
        clean_ctx = _validate_optional(context, "context", settings.max_text_chars)
    except ValueError as exc:
        logger.warning("Validation error in review_code: %s", exc)
        return f"[VALIDATION_ERROR] {exc}"

    logger.info("Executing review_code | lang=%s | code_len=%d", clean_lang, len(clean_code))
    prompt = build_review_code_prompt(clean_code, clean_lang, clean_ctx)
    return await _run_model("review_code", prompt)


@mcp.tool()
async def analyze_vulnerability(
    code: str,
    finding: str,
    scanner: str = "manual",
    file_path: str = "",
) -> str:
    """Analyze a security scanner finding against source code to assess true/false positive status.

    Args:
        code: Relevant source code around the finding (required, max 32000 chars).
        finding: Scanner alert or vulnerability description (required, max 12000 chars).
        scanner: Name of the scanner or source (e.g., 'semgrep', 'bandit', 'trivy', 'zap').
        file_path: Optional relative file path for context.
    """
    try:
        clean_code = _validate_non_empty(code, "code", settings.max_code_chars)
        clean_finding = _validate_non_empty(finding, "finding", settings.max_text_chars)
        clean_scanner = _validate_non_empty(scanner, "scanner", 64)
        clean_path = _validate_optional(file_path, "file_path", 512)
    except ValueError as exc:
        logger.warning("Validation error in analyze_vulnerability: %s", exc)
        return f"[VALIDATION_ERROR] {exc}"

    logger.info(
        "Executing analyze_vulnerability | scanner=%s | code_len=%d",
        clean_scanner,
        len(clean_code),
    )
    prompt = build_analyze_vulnerability_prompt(
        clean_code, clean_finding, clean_scanner, clean_path
    )
    return await _run_model("analyze_vulnerability", prompt)


@mcp.tool()
async def explain_security_finding(
    finding: str,
    severity: str = "unknown",
    cwe: str = "",
) -> str:
    """Explain a cybersecurity finding, its impact, and secure coding principles.

    Args:
        finding: The security finding title or description (required, max 12000 chars).
        severity: One of 'critical', 'high', 'medium', 'low', 'info', 'unknown'.
        cwe: Optional CWE identifier (e.g., 'CWE-89').
    """
    try:
        clean_finding = _validate_non_empty(finding, "finding", settings.max_text_chars)
        clean_severity = _validate_non_empty(severity, "severity", 32).lower()
        if clean_severity not in _VALID_SEVERITIES:
            raise ValueError(
                f"Invalid severity '{severity}'. Expected one of: {sorted(_VALID_SEVERITIES)}"
            )
        clean_cwe = _validate_optional(cwe, "cwe", 64)
    except ValueError as exc:
        logger.warning("Validation error in explain_security_finding: %s", exc)
        return f"[VALIDATION_ERROR] {exc}"

    logger.info("Executing explain_security_finding | severity=%s", clean_severity)
    prompt = build_explain_finding_prompt(clean_finding, clean_severity, clean_cwe)
    return await _run_model("explain_security_finding", prompt)


@mcp.tool()
async def suggest_secure_fix(
    code: str,
    vulnerability: str,
    language: str = "python",
) -> str:
    """Generate a secure remediation patch for a confirmed vulnerability.

    Args:
        code: Vulnerable source code snippet (required, max 32000 chars).
        vulnerability: Description of the vulnerability to fix (required, max 12000 chars).
        language: Programming language name (e.g., 'python', 'javascript').
    """
    try:
        clean_code = _validate_non_empty(code, "code", settings.max_code_chars)
        clean_vuln = _validate_non_empty(vulnerability, "vulnerability", settings.max_text_chars)
        clean_lang = _validate_language(language)
    except ValueError as exc:
        logger.warning("Validation error in suggest_secure_fix: %s", exc)
        return f"[VALIDATION_ERROR] {exc}"

    logger.info("Executing suggest_secure_fix | lang=%s | code_len=%d", clean_lang, len(clean_code))
    prompt = build_suggest_fix_prompt(clean_code, clean_vuln, clean_lang)
    return await _run_model("suggest_secure_fix", prompt)


@mcp.tool()
async def review_patch(
    original_code: str,
    patched_code: str,
    vulnerability: str,
    language: str = "python",
) -> str:
    """Independently review a proposed security patch for completeness and regressions.

    Args:
        original_code: Original vulnerable code (required, max 32000 chars).
        patched_code: Proposed patched code (required, max 32000 chars).
        vulnerability: The target vulnerability being remediated (required, max 12000 chars).
        language: Programming language name.
    """
    try:
        clean_orig = _validate_non_empty(original_code, "original_code", settings.max_code_chars)
        clean_patch = _validate_non_empty(patched_code, "patched_code", settings.max_code_chars)
        clean_vuln = _validate_non_empty(vulnerability, "vulnerability", settings.max_text_chars)
        clean_lang = _validate_language(language)
    except ValueError as exc:
        logger.warning("Validation error in review_patch: %s", exc)
        return f"[VALIDATION_ERROR] {exc}"

    logger.info("Executing review_patch | lang=%s", clean_lang)
    prompt = build_review_patch_prompt(clean_orig, clean_patch, clean_vuln, clean_lang)
    return await _run_model("review_patch", prompt)


@mcp.tool()
async def check_local_agent_status(model: str = "") -> str:
    """Check whether the configured local LLM provider is reachable and the model is available."""
    target = model.strip() if isinstance(model, str) and model.strip() else None
    health = await llm_client.check_health(model=target)
    return json.dumps(health, indent=2)


@mcp.tool()
async def structured_security_analysis(
    task_id: str,
    task_type: str,
    code: str,
    language: str = "python",
    finding: str = "",
    patched_code: str = "",
    model: str = "",
) -> str:
    """Run the configured local LLM in JSON mode and return a schema-validated AgentResponse JSON string."""
    used_model = settings.active_model
    provider_prefix = f"local-{settings.llm_provider}"
    try:
        clean_tid = _validate_non_empty(task_id, "task_id", 64)
        clean_ttype = _validate_non_empty(task_type, "task_type", 64)
        clean_code = _validate_non_empty(code, "code", settings.max_code_chars)
        clean_lang = _validate_language(language)
        clean_finding = _validate_optional(finding, "finding", settings.max_text_chars)
        clean_patch = _validate_optional(patched_code, "patched_code", settings.max_code_chars)
        clean_model = _validate_optional(model, "model", 128)
        if clean_model:
            if not _MODEL_RE.match(clean_model):
                raise ValueError(f"Invalid model identifier: '{clean_model}'.")
            used_model = clean_model
    except ValueError as exc:
        err_resp = AgentResponse(
            agent_id=f"{provider_prefix}:{used_model}",
            task_id=task_id[:64] if isinstance(task_id, str) and task_id.strip() else "invalid",
            task_type=task_type[:64] if isinstance(task_type, str) and task_type.strip() else "unknown",
            confidence=0.0,
            limitations=[str(exc)],
            execution_status="rejected",
        )
        return err_resp.model_dump_json(indent=2)

    prompt = build_structured_analysis_prompt(
        task_type=clean_ttype,
        code=clean_code,
        language=clean_lang,
        finding=clean_finding,
        patched_code=clean_patch,
    )
    try:
        raw_json = await llm_client.chat(SYSTEM_PROMPT, prompt, json_mode=True, model=used_model)
        parsed = json.loads(raw_json)
        if not isinstance(parsed, dict):
            raise ValueError("Model JSON output must be an object.")
        parsed["agent_id"] = f"{provider_prefix}:{used_model}"
        parsed["task_id"] = clean_tid
        parsed["task_type"] = clean_ttype
        parsed.setdefault("execution_status", "success")
        validated = AgentResponse.model_validate(parsed)
        return validated.model_dump_json(indent=2)
    except LLMClientError as exc:
        msg = str(exc)
        status = "timeout" if "timed out" in msg.lower() else ("unavailable" if "connect" in msg.lower() else "failed")
        return AgentResponse(
            agent_id=f"{provider_prefix}:{used_model}",
            task_id=clean_tid,
            task_type=clean_ttype,
            confidence=0.0,
            limitations=[msg],
            execution_status=status,  # type: ignore[arg-type]
        ).model_dump_json(indent=2)
    except (json.JSONDecodeError, ValidationError, ValueError) as exc:
        logger.warning("Invalid structured model output for task %s (%s): %s", clean_tid, used_model, exc)
        return AgentResponse(
            agent_id=f"{provider_prefix}:{used_model}",
            task_id=clean_tid,
            task_type=clean_ttype,
            confidence=0.0,
            limitations=[f"Invalid model JSON response: {exc}"],
            execution_status="failed",
        ).model_dump_json(indent=2)


def main() -> None:
    logger.info(
        "Starting cybersecurity-agent MCP server | provider=%s | model=%s | endpoint=%s",
        settings.llm_provider,
        settings.active_model,
        settings.active_base_url,
    )
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
