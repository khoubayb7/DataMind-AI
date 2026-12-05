from __future__ import annotations

from types import SimpleNamespace

import groq
import pytest

from src.ai.llm_engine import (
    GroqEngine,
    LLMConfigurationError,
    LLMError,
    LLMSettings,
    create_llm_engine,
)


class ProviderFailure(Exception):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def _install_fake_groq(monkeypatch, failure: Exception) -> None:
    def fail_request(**_kwargs):
        raise failure

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=fail_request))
    )
    monkeypatch.setattr(groq, "Groq", lambda **_kwargs: fake_client)


@pytest.mark.parametrize(
    ("failure", "message_fragment"),
    [
        (ProviderFailure("sensitive-token /private/path", 429), "Quota ou limite"),
        (ProviderFailure("sensitive-token /private/path", 401), "Authentification"),
        (ProviderFailure("sensitive-token /private/path", 503), "momentanément indisponible"),
        (ProviderFailure("sensitive-token /private/path", 408), "délai de réponse"),
        (TimeoutError("sensitive-token /private/path"), "délai de réponse"),
        (ProviderFailure("sensitive-token /private/path"), "Impossible de joindre"),
    ],
)
def test_provider_failures_are_translated_without_leaking_secrets_or_paths(
    monkeypatch, caplog, failure: Exception, message_fragment: str
) -> None:
    _install_fake_groq(monkeypatch, failure)
    engine = GroqEngine(api_key="test-secret-token", model="test-model", timeout_seconds=0.01)

    with pytest.raises(LLMError) as caught:
        engine.generate_json([{"role": "user", "content": "test"}])

    rendered = str(caught.value) + caplog.text
    assert message_fragment in str(caught.value)
    assert "test-secret-token" not in rendered
    assert "sensitive-token" not in rendered
    assert "/private/path" not in rendered
    assert caught.value.__cause__ is None
    assert caught.value.__suppress_context__


def test_missing_api_key_fails_before_client_construction(monkeypatch) -> None:
    def unexpected_client(**_kwargs):
        raise AssertionError("Le client ne doit pas être construit sans clé API")

    monkeypatch.setattr(groq, "Groq", unexpected_client)
    with pytest.raises(LLMConfigurationError, match="Aucune clé API"):
        create_llm_engine(LLMSettings("groq", None, "test-model", 1.0))


def test_invalid_timeout_configuration_is_rejected(monkeypatch) -> None:
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "0")
    with pytest.raises(LLMConfigurationError, match="compris entre"):
        LLMSettings.from_environment()
