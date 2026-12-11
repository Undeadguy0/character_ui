"""Integration tests for settings API secret-safety contract (T015 / feature 006).

Covers contracts in specs/006-web-interface/contracts/ui-api.md:
- GET /api/settings
- PUT /api/settings

Safety/validation properties asserted:
- GET/PUT never return secret values (only configured booleans)
- write-only secret replacement updates configured status
- omitted/empty secret input keeps existing configured status
- invalid URL/provider returns validation error (422)
"""

from __future__ import annotations

import logging
import os
from typing import Any

import pytest
from app.config import Settings
from httpx import AsyncClient
from pydantic import SecretStr

# Fake secrets used only in tests. Never use real provider credentials.
FAKE_LLM_SECRET = "sk-test-llm-secret-DO-NOT-LEAK-12345"
FAKE_EVALUATOR_SECRET = "ev-test-evaluator-secret-DO-NOT-LEAK-67890"
REPLACEMENT_LLM_SECRET = "sk-test-llm-replacement-SECRET-99999"

# Env vars that the settings service may mutate for process-runtime secret apply.
_SECRET_ENV_VARS = ("OPENAI_API_KEY", "EVALUATOR_API_KEY")


def _settings_payload(
    *,
    llm_api_key: str | None | object = ...,
    evaluator_api_key: str | None | object = ...,
    llm_provider_kind: str = "openai_compatible",
    llm_base_url: str | None = "https://llm.example.test/v1",
    llm_model: str = "gpt-test-model",
    evaluator_provider_kind: str = "jev",
    evaluator_display_name: str = "Jev",
    evaluator_enabled: bool = True,
) -> dict[str, Any]:
    """Build a valid PUT /api/settings payload.

    Secret fields are omitted by default (meaning "unchanged"). Pass None or a
    string to include them explicitly.
    """
    llm: dict[str, Any] = {
        "provider_kind": llm_provider_kind,
        "base_url": llm_base_url,
        "model": llm_model,
    }
    if llm_api_key is not ...:
        llm["api_key"] = llm_api_key

    evaluator: dict[str, Any] = {
        "provider_kind": evaluator_provider_kind,
        "display_name": evaluator_display_name,
        "enabled": evaluator_enabled,
    }
    if evaluator_api_key is not ...:
        evaluator["api_key"] = evaluator_api_key

    return {"llm": llm, "evaluator": evaluator}


def _assert_no_secret_fields(payload: dict[str, Any]) -> None:
    """Assert response shape never exposes raw secret fields."""
    llm = payload["llm"]
    evaluator = payload["evaluator"]

    assert "api_key" not in llm
    assert "api_key" not in evaluator
    assert set(llm.keys()) == {
        "provider_kind",
        "base_url",
        "model",
        "api_key_configured",
    }
    assert set(evaluator.keys()) == {
        "provider_kind",
        "display_name",
        "enabled",
        "api_key_configured",
    }
    assert payload["ui"] == {"secrets_write_only": True}
    assert isinstance(payload["updated_at"], str) and payload["updated_at"]


def _assert_no_secret_values(response_text: str, *secrets: str) -> None:
    """Assert no raw secret value appears anywhere in a serialized response."""
    for secret in secrets:
        assert secret not in response_text


@pytest.fixture(autouse=True)
def _isolate_secret_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prevent secret env mutations from leaking across tests.

    The settings service may set process env vars when a write-only secret is
    replaced. Monkeypatch ensures restoration after each test.
    """
    for name in _SECRET_ENV_VARS:
        monkeypatch.delenv(name, raising=False)


def _clear_runtime_secrets(test_settings: Settings) -> None:
    """Reset in-memory secret fields on the per-test Settings object."""
    test_settings.openai_api_key = SecretStr("")
    test_settings.evaluator_api_key = SecretStr("")


async def test_get_settings_returns_non_secret_shape_and_configured_status(
    client: AsyncClient,
    test_settings: Settings,
) -> None:
    """GET /api/settings returns only non-secret fields and configured booleans."""
    test_settings.openai_api_key = SecretStr(FAKE_LLM_SECRET)
    test_settings.evaluator_api_key = SecretStr("")

    response = await client.get("/api/settings")

    assert response.status_code == 200
    payload = response.json()
    _assert_no_secret_fields(payload)
    _assert_no_secret_values(response.text, FAKE_LLM_SECRET)

    assert payload["llm"]["provider_kind"] == "openai_compatible"
    assert payload["llm"]["model"]  # non-empty
    assert payload["llm"]["api_key_configured"] is True
    assert payload["evaluator"]["api_key_configured"] is False


async def test_put_settings_never_returns_secret_and_updates_non_secret_fields(
    client: AsyncClient,
    test_settings: Settings,
) -> None:
    """PUT /api/settings applies non-secret updates and never echoes secrets."""
    _clear_runtime_secrets(test_settings)

    response = await client.put(
        "/api/settings",
        json=_settings_payload(
            llm_api_key=FAKE_LLM_SECRET,
            evaluator_api_key=None,  # explicit null means unchanged
            llm_base_url="https://proxy.example.test/v1",
            llm_model="gpt-4o-mini-test",
            evaluator_provider_kind="http_json",
            evaluator_display_name="Local evaluator",
            evaluator_enabled=False,
        ),
    )

    assert response.status_code == 200
    payload = response.json()
    _assert_no_secret_fields(payload)
    _assert_no_secret_values(response.text, FAKE_LLM_SECRET)

    assert payload["llm"]["provider_kind"] == "openai_compatible"
    assert payload["llm"]["base_url"] == "https://proxy.example.test/v1"
    assert payload["llm"]["model"] == "gpt-4o-mini-test"
    assert payload["llm"]["api_key_configured"] is True

    assert payload["evaluator"]["provider_kind"] == "http_json"
    assert payload["evaluator"]["display_name"] == "Local evaluator"
    assert payload["evaluator"]["enabled"] is False
    # Evaluator secret was null/unchanged and runtime had no secret.
    assert payload["evaluator"]["api_key_configured"] is False

    # Follow-up GET must also stay secret-safe and reflect persisted state.
    get_response = await client.get("/api/settings")
    assert get_response.status_code == 200
    get_payload = get_response.json()
    _assert_no_secret_fields(get_payload)
    _assert_no_secret_values(get_response.text, FAKE_LLM_SECRET)
    assert get_payload["llm"]["base_url"] == "https://proxy.example.test/v1"
    assert get_payload["llm"]["model"] == "gpt-4o-mini-test"
    assert get_payload["llm"]["api_key_configured"] is True
    assert get_payload["evaluator"]["provider_kind"] == "http_json"
    assert get_payload["evaluator"]["display_name"] == "Local evaluator"
    assert get_payload["evaluator"]["enabled"] is False


async def test_put_settings_secret_replacement_updates_status_without_echo(
    client: AsyncClient,
    test_settings: Settings,
) -> None:
    """Write-only secret replacement updates configured status but never returns it."""
    _clear_runtime_secrets(test_settings)

    # Initial replacement configures LLM key.
    first = await client.put(
        "/api/settings",
        json=_settings_payload(llm_api_key=FAKE_LLM_SECRET),
    )
    assert first.status_code == 200
    first_payload = first.json()
    _assert_no_secret_fields(first_payload)
    _assert_no_secret_values(first.text, FAKE_LLM_SECRET)
    assert first_payload["llm"]["api_key_configured"] is True

    # Replacement with a different secret keeps configured status true and does
    # not echo.
    second = await client.put(
        "/api/settings",
        json=_settings_payload(
            llm_api_key=REPLACEMENT_LLM_SECRET,
            llm_model="gpt-test-model-v2",
        ),
    )
    assert second.status_code == 200
    second_payload = second.json()
    _assert_no_secret_fields(second_payload)
    _assert_no_secret_values(second.text, FAKE_LLM_SECRET, REPLACEMENT_LLM_SECRET)
    assert second_payload["llm"]["api_key_configured"] is True
    assert second_payload["llm"]["model"] == "gpt-test-model-v2"

    # Server-side runtime received the replacement (process-only apply), but the
    # API still must not expose it.
    assert test_settings.openai_api_key.get_secret_value() == REPLACEMENT_LLM_SECRET
    assert os.environ.get("OPENAI_API_KEY") == REPLACEMENT_LLM_SECRET


async def test_put_settings_empty_or_omitted_secret_keeps_existing_status(
    client: AsyncClient,
    test_settings: Settings,
) -> None:
    """Empty/omitted secret inputs do not clear an existing configured secret."""
    test_settings.openai_api_key = SecretStr(FAKE_LLM_SECRET)
    test_settings.evaluator_api_key = SecretStr(FAKE_EVALUATOR_SECRET)

    # Omit secrets entirely and change only non-secret fields.
    omitted = await client.put(
        "/api/settings",
        json=_settings_payload(
            llm_model="model-after-omitted-secret",
            evaluator_display_name="Evaluator after omit",
        ),
    )
    assert omitted.status_code == 200
    omitted_payload = omitted.json()
    _assert_no_secret_fields(omitted_payload)
    _assert_no_secret_values(omitted.text, FAKE_LLM_SECRET, FAKE_EVALUATOR_SECRET)
    assert omitted_payload["llm"]["api_key_configured"] is True
    assert omitted_payload["evaluator"]["api_key_configured"] is True
    assert omitted_payload["llm"]["model"] == "model-after-omitted-secret"
    assert omitted_payload["evaluator"]["display_name"] == "Evaluator after omit"

    # Explicit empty string also means "unchanged".
    emptied = await client.put(
        "/api/settings",
        json=_settings_payload(
            llm_api_key="",
            evaluator_api_key="",
            llm_model="model-after-empty-secret",
        ),
    )
    assert emptied.status_code == 200
    emptied_payload = emptied.json()
    _assert_no_secret_fields(emptied_payload)
    _assert_no_secret_values(emptied.text, FAKE_LLM_SECRET, FAKE_EVALUATOR_SECRET)
    assert emptied_payload["llm"]["api_key_configured"] is True
    assert emptied_payload["evaluator"]["api_key_configured"] is True
    assert emptied_payload["llm"]["model"] == "model-after-empty-secret"

    # Runtime secrets must remain the originals (empty input never clears).
    assert test_settings.openai_api_key.get_secret_value() == FAKE_LLM_SECRET
    assert test_settings.evaluator_api_key.get_secret_value() == FAKE_EVALUATOR_SECRET


async def test_put_settings_validation_error_never_exposes_secret_in_response_or_logs(
    client: AsyncClient,
    test_settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Invalid update must not leak a submitted secret in response body or logs."""
    _clear_runtime_secrets(test_settings)

    with caplog.at_level(logging.WARNING):
        response = await client.put(
            "/api/settings",
            json=_settings_payload(
                llm_api_key=FAKE_LLM_SECRET,
                evaluator_api_key=FAKE_EVALUATOR_SECRET,
                llm_base_url="ftp://invalid.example.test",  # invalid scheme -> 422
            ),
        )

    assert response.status_code == 422
    payload = response.json()
    assert payload["error"]["code"] == "validation_error"
    message = payload["error"]["message"]
    assert "http://" in message or "https://" in message

    # The submitted secrets must not appear in the error response.
    _assert_no_secret_values(response.text, FAKE_LLM_SECRET, FAKE_EVALUATOR_SECRET)
    assert "api_key" not in str(payload["error"])

    # The submitted secrets must not appear in any captured logs.
    assert FAKE_LLM_SECRET not in caplog.text
    assert FAKE_EVALUATOR_SECRET not in caplog.text

    # Invalid request must not apply the submitted secret to runtime.
    assert test_settings.openai_api_key.get_secret_value() == ""
    assert test_settings.evaluator_api_key.get_secret_value() == ""
    assert os.environ.get("OPENAI_API_KEY") is None
    assert os.environ.get("EVALUATOR_API_KEY") is None


async def test_put_settings_internal_error_never_exposes_secret_in_response_or_logs(
    client: AsyncClient,
    test_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Internal failure path must keep submitted secrets out of response and logs."""
    _clear_runtime_secrets(test_settings)

    async def _boom(self: object, payload: object) -> Any:
        raise RuntimeError("simulated settings storage failure")

    monkeypatch.setattr(
        "app.services.settings_service.SettingsService.update_settings",
        _boom,
    )

    with caplog.at_level(logging.ERROR):
        response = await client.put(
            "/api/settings",
            json=_settings_payload(
                llm_api_key=FAKE_LLM_SECRET,
                evaluator_api_key=FAKE_EVALUATOR_SECRET,
                llm_model="model-on-failure",
            ),
        )

    assert response.status_code == 500
    payload = response.json()
    assert payload["error"] == {
        "code": "internal_error",
        "message": "Не удалось сохранить настройки.",
    }

    # The submitted secrets must not appear in the error response.
    _assert_no_secret_values(response.text, FAKE_LLM_SECRET, FAKE_EVALUATOR_SECRET)

    # The submitted secrets must not appear in logs (including exception logs).
    assert FAKE_LLM_SECRET not in caplog.text
    assert FAKE_EVALUATOR_SECRET not in caplog.text

    # A representative log record is present for the failure path (sanity check
    # that we actually exercised logging), while still secret-free.
    error_records = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert any(
        "Failed to update application settings" in r.getMessage() for r in error_records
    )


async def test_put_settings_rejects_invalid_provider_with_422(
    client: AsyncClient,
    test_settings: Settings,
) -> None:
    """Invalid provider kind is rejected as a validation error (422)."""
    _clear_runtime_secrets(test_settings)

    response = await client.put(
        "/api/settings",
        json=_settings_payload(
            llm_provider_kind="not_a_real_provider",
            llm_api_key=FAKE_LLM_SECRET,
        ),
    )

    assert response.status_code == 422
    _assert_no_secret_values(response.text, FAKE_LLM_SECRET)

    payload = response.json()
    # FastAPI/Pydantic validation shape; ensure no secret-like field is echoed.
    assert "detail" in payload or "error" in payload
    assert "api_key" not in response.text


async def test_put_settings_rejects_invalid_base_url_with_422(
    client: AsyncClient,
    test_settings: Settings,
) -> None:
    """Invalid LLM base URL is rejected as a validation error (422)."""
    _clear_runtime_secrets(test_settings)

    response = await client.put(
        "/api/settings",
        json=_settings_payload(
            llm_base_url="ftp://not-http.example.test",
            llm_api_key=FAKE_LLM_SECRET,
        ),
    )

    assert response.status_code == 422
    _assert_no_secret_values(response.text, FAKE_LLM_SECRET)

    payload = response.json()
    assert "detail" in payload or "error" in payload

    # Invalid update must not persist a broken URL.
    get_response = await client.get("/api/settings")
    assert get_response.status_code == 200
    get_payload = get_response.json()
    assert get_payload["llm"]["base_url"] != "ftp://not-http.example.test"
