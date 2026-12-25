"""Unit tests for OllamaClient using mocked HTTP responses (no live Ollama needed)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
import requests

from src.ai.ollama_client import OllamaClient
from src.exceptions import (
    OllamaConnectionError,
    OllamaModelUnavailableError,
    OllamaResponseError,
)


def _mock_response(status_code: int = 200, json_data: object = None, text: str = "") -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.text = text
    if json_data is None:
        resp.json.side_effect = ValueError("No JSON")
    else:
        resp.json.return_value = json_data
    return resp


def test_health_check_connected_and_model_present() -> None:
    client = OllamaClient(base_url="http://localhost:11434", model="llama3.2:3b", timeout_seconds=5)
    with patch("requests.get", return_value=_mock_response(200, {"models": [{"name": "llama3.2:3b"}]})):
        status = client.check_health()
    assert status.is_available is True
    assert status.model_available is True
    assert status.available_models == ["llama3.2:3b"]


def test_health_check_model_missing() -> None:
    client = OllamaClient(base_url="http://localhost:11434", model="llama3.2:3b", timeout_seconds=5)
    with patch("requests.get", return_value=_mock_response(200, {"models": [{"name": "mistral:7b"}]})):
        status = client.check_health()
    assert status.is_available is True
    assert status.model_available is False
    assert "ollama pull" in status.message


def test_health_check_connection_failure_is_graceful() -> None:
    client = OllamaClient(base_url="http://localhost:11434", model="llama3.2:3b", timeout_seconds=5)
    with patch("requests.get", side_effect=requests.ConnectionError("refused")):
        status = client.check_health()
    assert status.is_available is False
    assert status.model_available is False
    assert "Could not connect" in status.message


def test_chat_success_and_error_handling() -> None:
    client = OllamaClient(base_url="http://localhost:11434", model="llama3.2:3b", timeout_seconds=5)

    with patch(
        "requests.post",
        return_value=_mock_response(200, {"message": {"role": "assistant", "content": "  Do Task A first.  "}}),
    ):
        reply = client.chat([{"role": "user", "content": "What first?"}])
    assert reply == "Do Task A first."

    with patch("requests.post", side_effect=requests.Timeout("slow")):
        with pytest.raises(OllamaConnectionError):
            client.chat([{"role": "user", "content": "Hi"}])

    with patch("requests.post", return_value=_mock_response(404, {"error": "model not found"})):
        with pytest.raises(OllamaModelUnavailableError):
            client.chat([{"role": "user", "content": "Hi"}])

    with patch("requests.post", return_value=_mock_response(200, {"unexpected": True})):
        with pytest.raises(OllamaResponseError):
            client.chat([{"role": "user", "content": "Hi"}])

    with patch("requests.post", return_value=_mock_response(200, None, text="not json")):
        with pytest.raises(OllamaResponseError):
            client.chat([{"role": "user", "content": "Hi"}])

    with patch("requests.post", return_value=_mock_response(200, {"message": {"content": "   "}})):
        with pytest.raises(OllamaResponseError):
            client.chat([{"role": "user", "content": "Hi"}])
