"""Configuration and logging setup for the local Cybersecurity MCP server."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "mcp_server.log"

_ALLOWED_LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


def _validate_local_url(raw_url: str, env_name: str = "LLM_BASE_URL") -> str:
    """Ensure the local LLM endpoint is strictly localhost (never public internet)."""
    parsed = urlparse(raw_url)
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in _ALLOWED_LOCAL_HOSTS:
        raise ValueError(
            f"Refusing non-local {env_name} '{raw_url}'. "
            "Only localhost / 127.0.0.1 / ::1 is permitted."
        )
    return raw_url.rstrip("/")


def _validate_local_ollama_url(raw_url: str) -> str:
    """Backward-compatible alias for localhost URL validation."""
    return _validate_local_url(raw_url, "OLLAMA_BASE_URL")


@dataclass(frozen=True)
class Settings:
    """Runtime configuration for the MCP server."""

    llm_provider: str = "llamacpp"
    llamacpp_base_url: str = "http://127.0.0.1:8080"
    llamacpp_model: str = "qwen3.5-4b-uncensored"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5-coder:3b"
    enable_thinking: bool = False
    max_tokens: int = 2048
    request_timeout_sec: float = 150.0
    connect_timeout_sec: float = 5.0
    max_code_chars: int = 32000
    max_text_chars: int = 12000

    @property
    def active_base_url(self) -> str:
        return self.llamacpp_base_url if self.llm_provider == "llamacpp" else self.ollama_base_url

    @property
    def active_model(self) -> str:
        return self.llamacpp_model if self.llm_provider == "llamacpp" else self.ollama_model

    @classmethod
    def from_env(cls) -> "Settings":
        provider = os.getenv("LLM_PROVIDER", "llamacpp").strip().lower()
        if provider not in {"llamacpp", "ollama"}:
            raise ValueError(f"Unsupported LLM_PROVIDER '{provider}'. Expected 'llamacpp' or 'ollama'.")

        llamacpp_url = _validate_local_url(
            os.getenv("LLAMACPP_BASE_URL", "http://127.0.0.1:8080"),
            "LLAMACPP_BASE_URL",
        )
        ollama_url = _validate_local_url(
            os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
            "OLLAMA_BASE_URL",
        )
        enable_thinking = os.getenv("LLM_ENABLE_THINKING", "false").strip().lower() in {"1", "true", "yes"}
        return cls(
            llm_provider=provider,
            llamacpp_base_url=llamacpp_url,
            llamacpp_model=os.getenv("LLAMACPP_MODEL", "qwen3.5-4b-uncensored"),
            ollama_base_url=ollama_url,
            ollama_model=os.getenv("OLLAMA_MODEL", "qwen2.5-coder:3b"),
            enable_thinking=enable_thinking,
            max_tokens=int(os.getenv("LLM_MAX_TOKENS", "2048")),
            request_timeout_sec=float(os.getenv("OLLAMA_TIMEOUT_SEC", "150.0")),
            connect_timeout_sec=float(os.getenv("OLLAMA_CONNECT_TIMEOUT_SEC", "5.0")),
            max_code_chars=int(os.getenv("MCP_MAX_CODE_CHARS", "32000")),
            max_text_chars=int(os.getenv("MCP_MAX_TEXT_CHARS", "12000")),
        )


def configure_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure file + stderr logging (stdout is reserved for MCP stdio)."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("cybersec_mcp")
    if logger.handlers:
        return logger

    logger.setLevel(level)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stderr_handler = logging.StreamHandler()
    stderr_handler.setFormatter(formatter)
    logger.addHandler(stderr_handler)

    logger.propagate = False
    return logger
