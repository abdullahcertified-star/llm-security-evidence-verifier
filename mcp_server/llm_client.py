"""Configurable local LLM provider abstraction (llama.cpp OpenAI API & Ollama)."""

from __future__ import annotations

import logging
import re
import time
from typing import Protocol

import httpx

from .config import Settings

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)


class LLMClientError(RuntimeError):
    """Raised when a local LLM provider fails or returns an invalid response."""


class LLMClient(Protocol):
    """Protocol implemented by local LLM provider clients."""

    async def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        json_mode: bool = False,
        model: str | None = None,
    ) -> str: ...

    async def check_health(self, model: str | None = None) -> dict[str, object]: ...


def clean_model_output(content: str, json_mode: bool = False) -> str:
    """Strip inline <think> blocks and extract JSON object if fenced."""
    cleaned = _THINK_BLOCK_RE.sub("", content).strip()
    if json_mode:
        match = _JSON_FENCE_RE.search(cleaned)
        if match:
            cleaned = match.group(1).strip()
    return cleaned


class LlamaCppClient:
    """Async client for local llama.cpp server (/v1/chat/completions)."""

    def __init__(self, settings: Settings, logger: logging.Logger) -> None:
        self._settings = settings
        self._logger = logger

    async def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        json_mode: bool = False,
        model: str | None = None,
    ) -> str:
        target_model = model.strip() if model and model.strip() else self._settings.llamacpp_model
        url = f"{self._settings.llamacpp_base_url}/v1/chat/completions"
        payload: dict[str, object] = {
            "model": target_model,
            "stream": False,
            "temperature": 0.2 if json_mode else 0.6,
            "top_p": 0.95,
            "max_tokens": self._settings.max_tokens,
            "chat_template_kwargs": {"enable_thinking": self._settings.enable_thinking},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        timeout = httpx.Timeout(
            timeout=self._settings.request_timeout_sec,
            connect=self._settings.connect_timeout_sec,
        )

        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(url, json=payload)
        except httpx.ConnectError as exc:
            self._logger.error("Cannot connect to local llama.cpp at %s: %s", url, exc)
            raise LLMClientError(
                f"Cannot connect to local llama.cpp server at {self._settings.llamacpp_base_url}. "
                "Ensure start_llama_server.ps1 / llama-server.exe is running locally."
            ) from exc
        except httpx.TimeoutException as exc:
            self._logger.error("llama.cpp request timed out after %.1fs: %s", self._settings.request_timeout_sec, exc)
            raise LLMClientError(
                f"Local llama.cpp request timed out after {self._settings.request_timeout_sec:.0f}s."
            ) from exc
        except httpx.HTTPError as exc:
            self._logger.error("HTTP error calling llama.cpp: %s", exc)
            raise LLMClientError(f"HTTP error communicating with local llama.cpp: {exc}") from exc

        elapsed = time.perf_counter() - start
        if response.status_code != 200:
            detail = response.text[:300]
            self._logger.error("llama.cpp returned HTTP %s: %s", response.status_code, detail)
            raise LLMClientError(f"llama.cpp returned HTTP {response.status_code}: {detail}")

        try:
            data = response.json()
        except ValueError as exc:
            self._logger.error("Invalid JSON from llama.cpp: %s", exc)
            raise LLMClientError("Local llama.cpp returned invalid JSON.") from exc

        choices = data.get("choices") or []
        message = choices[0].get("message", {}) if choices else {}
        content = message.get("content") or ""
        if not isinstance(content, str) or not content.strip():
            # Fallback if reasoning_content consumed tokens without final content
            reasoning = message.get("reasoning_content") or ""
            if isinstance(reasoning, str) and reasoning.strip() and not json_mode:
                content = reasoning
            else:
                self._logger.error("Empty content in llama.cpp response: %s", data)
                raise LLMClientError("Local llama.cpp returned an empty response.")

        cleaned = clean_model_output(content, json_mode=json_mode)
        timings = data.get("timings") or {}
        self._logger.info(
            "llama.cpp chat completed | model=%s | elapsed=%.2fs | predicted_n=%s | tok_s=%.2f",
            target_model,
            elapsed,
            timings.get("predicted_n", "?"),
            float(timings.get("predicted_per_second", 0.0) or 0.0),
        )
        return cleaned

    async def check_health(self, model: str | None = None) -> dict[str, object]:
        target_model = model.strip() if model and model.strip() else self._settings.llamacpp_model
        health_url = f"{self._settings.llamacpp_base_url}/health"
        models_url = f"{self._settings.llamacpp_base_url}/v1/models"
        timeout = httpx.Timeout(timeout=self._settings.connect_timeout_sec)
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                h_resp = await client.get(health_url)
                if h_resp.status_code != 200:
                    return {
                        "provider": "llamacpp",
                        "available": False,
                        "model": target_model,
                        "model_loaded": False,
                        "error": f"HTTP {h_resp.status_code}",
                    }
                m_resp = await client.get(models_url)
                model_ids = [m.get("id", "") for m in m_resp.json().get("data", [])] if m_resp.status_code == 200 else []
                return {
                    "provider": "llamacpp",
                    "available": True,
                    "endpoint": self._settings.llamacpp_base_url,
                    "model": target_model,
                    "model_loaded": bool(model_ids) and (target_model in model_ids or len(model_ids) > 0),
                    "installed_models": model_ids,
                }
        except Exception as exc:
            return {
                "provider": "llamacpp",
                "available": False,
                "endpoint": self._settings.llamacpp_base_url,
                "model": target_model,
                "model_loaded": False,
                "error": str(exc),
            }


def create_llm_client(settings: Settings, logger: logging.Logger) -> LLMClient:
    """Factory returning the configured local LLM provider client."""
    if settings.llm_provider == "llamacpp":
        return LlamaCppClient(settings=settings, logger=logger)
    from .ollama_client import OllamaClient

    return OllamaClient(settings=settings, logger=logger)
