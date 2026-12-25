"""HTTP client for communicating with a locally running Ollama server."""

from __future__ import annotations

from typing import Dict, List, Optional

import requests

from config import CONFIG
from src.exceptions import (
    OllamaConnectionError,
    OllamaModelUnavailableError,
    OllamaResponseError,
)
from src.logging_config import get_logger
from src.schemas.assistant import OllamaHealthStatus

logger = get_logger("ai.ollama_client")


def _model_matches(configured: str, available_models: List[str]) -> bool:
    """Return True if configured model name matches an installed Ollama model."""
    target = configured.strip().lower()
    if not target:
        return False
    normalized = [m.strip().lower() for m in available_models]
    if target in normalized:
        return True
    if ":" not in target and f"{target}:latest" in normalized:
        return True
    return False


class OllamaClient:
    """Lightweight REST client for Ollama's `/api/tags` and `/api/chat` endpoints."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
    ) -> None:
        self.base_url = (base_url or CONFIG.ollama_base_url).strip().rstrip("/")
        self.model = (model or CONFIG.ollama_model).strip() or "llama3.2:3b"
        self.timeout_seconds = timeout_seconds or CONFIG.ollama_timeout_seconds

    def list_models(self) -> List[str]:
        """Fetch installed model names from Ollama `/api/tags`."""
        url = f"{self.base_url}/api/tags"
        try:
            resp = requests.get(url, timeout=min(self.timeout_seconds, 10))
        except requests.Timeout as exc:
            logger.warning("Ollama health check timed out at %s", url)
            raise OllamaConnectionError(
                f"Timed out connecting to Ollama at {self.base_url}. Ensure Ollama is running."
            ) from exc
        except requests.RequestException as exc:
            logger.warning("Ollama connection failed at %s: %s", url, exc)
            raise OllamaConnectionError(
                f"Could not connect to Ollama at {self.base_url}. "
                "Please start Ollama and click Retry."
            ) from exc

        if resp.status_code != 200:
            logger.warning("Ollama /api/tags returned HTTP %s", resp.status_code)
            raise OllamaResponseError(
                f"Ollama returned unexpected status HTTP {resp.status_code} while listing models."
            )

        try:
            data = resp.json()
        except ValueError as exc:
            raise OllamaResponseError("Ollama returned invalid JSON while listing models.") from exc

        raw_models = data.get("models")
        if not isinstance(raw_models, list):
            raise OllamaResponseError("Ollama response did not contain a valid 'models' list.")

        names: List[str] = []
        for entry in raw_models:
            if isinstance(entry, dict) and isinstance(entry.get("name"), str):
                names.append(entry["name"])
        return names

    def check_health(self) -> OllamaHealthStatus:
        """Return structured health information without raising on expected outages."""
        try:
            models = self.list_models()
        except OllamaConnectionError as exc:
            return OllamaHealthStatus(
                is_available=False,
                model_available=False,
                base_url=self.base_url,
                configured_model=self.model,
                available_models=[],
                message=str(exc),
            )
        except OllamaResponseError as exc:
            return OllamaHealthStatus(
                is_available=False,
                model_available=False,
                base_url=self.base_url,
                configured_model=self.model,
                available_models=[],
                message=str(exc),
            )

        has_model = _model_matches(self.model, models)
        if has_model:
            msg = f"Connected to Ollama. Model '{self.model}' is ready."
        else:
            installed_str = ", ".join(models) if models else "none"
            msg = (
                f"Ollama is running, but model '{self.model}' is not installed "
                f"(installed: {installed_str}). Run: ollama pull {self.model}"
            )

        return OllamaHealthStatus(
            is_available=True,
            model_available=has_model,
            base_url=self.base_url,
            configured_model=self.model,
            available_models=models,
            message=msg,
        )

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
    ) -> str:
        """Send a non-streaming chat completion request to Ollama `/api/chat`."""
        if not messages:
            raise OllamaResponseError("Cannot send an empty message list to Ollama.")

        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        try:
            resp = requests.post(url, json=payload, timeout=self.timeout_seconds)
        except requests.Timeout as exc:
            logger.error("Ollama chat request timed out after %ss", self.timeout_seconds)
            raise OllamaConnectionError(
                f"Ollama took longer than {self.timeout_seconds}s to respond. Please retry."
            ) from exc
        except requests.RequestException as exc:
            logger.error("Ollama chat connection error: %s", exc)
            raise OllamaConnectionError(
                f"Could not reach Ollama at {self.base_url}. Ensure the service is running."
            ) from exc

        if resp.status_code == 404:
            raise OllamaModelUnavailableError(
                f"Model '{self.model}' is not available on Ollama. "
                f"Install it with: ollama pull {self.model}"
            )

        if resp.status_code != 200:
            error_detail = ""
            try:
                body = resp.json()
                error_detail = str(body.get("error", ""))
            except ValueError:
                error_detail = resp.text[:200]
            if "not found" in error_detail.lower():
                raise OllamaModelUnavailableError(
                    f"Model '{self.model}' was not found on Ollama ({error_detail})."
                )
            logger.error("Ollama chat error HTTP %s: %s", resp.status_code, error_detail)
            raise OllamaResponseError(
                f"Ollama returned an error (HTTP {resp.status_code}): {error_detail or 'Unknown error'}."
            )

        try:
            data = resp.json()
        except ValueError as exc:
            raise OllamaResponseError("Ollama returned malformed JSON in chat response.") from exc

        message_obj = data.get("message")
        if not isinstance(message_obj, dict) or not isinstance(message_obj.get("content"), str):
            raise OllamaResponseError(
                "Ollama response did not contain a valid 'message.content' field."
            )

        content = message_obj["content"].strip()
        if not content:
            raise OllamaResponseError("Ollama returned an empty response. Please try again.")
        return content
