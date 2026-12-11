"""Async client for communicating with the local Ollama HTTP API."""

from __future__ import annotations

import logging
import time

import httpx

from .config import Settings
from .llm_client import LLMClientError


class OllamaError(LLMClientError):
    """Raised when the local Ollama service fails or returns an invalid response."""


class OllamaClient:
    """Thin async wrapper around the local Ollama /api/chat endpoint."""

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
        """Send a non-streaming chat completion request to local Ollama."""
        target_model = model.strip() if model and model.strip() else self._settings.ollama_model
        url = f"{self._settings.ollama_base_url}/api/chat"
        payload: dict[str, object] = {
            "model": target_model,
            "stream": False,
            "options": {"temperature": 0.1},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if json_mode:
            payload["format"] = "json"
        timeout = httpx.Timeout(
            timeout=self._settings.request_timeout_sec,
            connect=self._settings.connect_timeout_sec,
        )

        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(url, json=payload)
        except httpx.ConnectError as exc:
            self._logger.error("Cannot connect to local Ollama at %s: %s", url, exc)
            raise OllamaError(
                f"Cannot connect to local Ollama at {self._settings.ollama_base_url}. "
                "Ensure Ollama is running locally."
            ) from exc
        except httpx.TimeoutException as exc:
            self._logger.error("Ollama request timed out after %.1fs: %s", self._settings.request_timeout_sec, exc)
            raise OllamaError(
                f"Local Ollama request timed out after {self._settings.request_timeout_sec:.0f}s."
            ) from exc
        except httpx.HTTPError as exc:
            self._logger.error("HTTP error calling Ollama: %s", exc)
            raise OllamaError(f"HTTP error communicating with local Ollama: {exc}") from exc

        elapsed = time.perf_counter() - start
        if response.status_code != 200:
            detail = response.text[:300]
            self._logger.error("Ollama returned HTTP %s: %s", response.status_code, detail)
            raise OllamaError(f"Ollama returned HTTP {response.status_code}: {detail}")

        try:
            data = response.json()
        except ValueError as exc:
            self._logger.error("Invalid JSON from Ollama: %s", exc)
            raise OllamaError("Local Ollama returned invalid JSON.") from exc

        content = data.get("message", {}).get("content")
        if not isinstance(content, str) or not content.strip():
            self._logger.error("Empty or missing content in Ollama response: %s", data)
            raise OllamaError("Local Ollama returned an empty response.")

        self._logger.info(
            "Ollama chat completed | model=%s | elapsed=%.2fs | eval_count=%s",
            target_model,
            elapsed,
            data.get("eval_count", "?"),
        )
        return content.strip()

    async def check_health(self, model: str | None = None) -> dict[str, object]:
        """Verify local Ollama is reachable and the configured model is available."""
        target_model = model.strip() if model and model.strip() else self._settings.ollama_model
        url = f"{self._settings.ollama_base_url}/api/tags"
        timeout = httpx.Timeout(timeout=self._settings.connect_timeout_sec)
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.get(url)
            if response.status_code != 200:
                return {"available": False, "model": target_model, "model_loaded": False, "error": f"HTTP {response.status_code}"}
            models = [m.get("name", "") for m in response.json().get("models", [])]
            return {
                "available": True,
                "model": target_model,
                "model_loaded": target_model in models,
                "installed_models": models,
            }
        except Exception as exc:
            return {"available": False, "model": target_model, "model_loaded": False, "error": str(exc)}
