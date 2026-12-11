"""Integration tests for style feedback/explicit-request APIs (US2 / T018).

Covers contract in specs/005-rss-news-style-adaptation/contracts/style-api.md:
- GET /api/style
- GET /api/style/history
- POST /api/style/feedback
- POST /api/style/requests

Validation/error cases:
- 404 for unknown/non-character feedback target message
- 422 for invalid feedback value

Also verifies auditable applied changes/history and that feedback targets a
real character message created through the chat flow.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from app.config import Settings
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.conftest import FakeLLMClient

# Contract fields for StyleParameter.
STYLE_PARAMETER_FIELDS = {"value", "min", "max", "default"}

# Contract fields for StyleProfile/StyleProfileResponse.
STYLE_PROFILE_FIELDS = {
    "character_id",
    "parameters",
    "sensitivity_overrides",
    "half_life_overrides",
    "updated_at",
}

EXPECTED_STYLE_PARAMETERS = {
    "initiative",
    "verbosity",
    "formality",
    "humor",
    "topic_focus",
}

# Contract fields for a style change history event.
STYLE_HISTORY_EVENT_FIELDS = {
    "id",
    "created_at",
    "trigger",
    "reason",
    "message_id",
    "parameter",
    "old_value",
    "new_value",
    "applied",
}

# Contract fields for applied change entries.
STYLE_APPLIED_CHANGE_FIELDS = {"parameter", "old_value", "new_value", "reason"}


def _parse_sse_events(body: str) -> list[tuple[str, dict[str, Any]]]:
    """Parse named SSE events with JSON data payloads from a response body."""
    events: list[tuple[str, dict[str, Any]]] = []
    for block in body.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        event_name: str | None = None
        data_lines: list[str] = []
        for line in block.splitlines():
            if line.startswith("event:"):
                event_name = line.removeprefix("event:").strip()
            elif line.startswith("data:"):
                data_lines.append(line.removeprefix("data:").strip())
        if event_name is None:
            continue
        payload = json.loads("\n".join(data_lines)) if data_lines else {}
        events.append((event_name, payload))
    return events


async def _read_sse_body(
    client: AsyncClient,
    conversation_id: str,
    message_id: str,
) -> str:
    """Consume the reply SSE stream and return the raw body text."""
    async with client.stream(
        "GET",
        f"/api/conversations/{conversation_id}/messages/{message_id}/reply/stream",
    ) as stream_response:
        assert stream_response.status_code == 200
        content_type = stream_response.headers.get("content-type", "")
        assert "text/event-stream" in content_type
        body = ""
        async for text in stream_response.aiter_text():
            body += text
    return body


async def _create_character_and_conversation(
    client: AsyncClient,
    *,
    name: str = "Мира",
) -> dict[str, str]:
    """Create a character and a conversation for conversation-scoped chat APIs."""
    create_character = await client.post(
        "/api/characters",
        json={"name": name, "system_prompt": ""},
    )
    assert create_character.status_code == 201
    character = create_character.json()["character"]
    character_id = character["id"]

    create_conversation = await client.post(
        f"/api/characters/{character_id}/conversations",
        json={"title": "Стиль"},
    )
    assert create_conversation.status_code == 201
    conversation = create_conversation.json()["conversation"]
    assert conversation["character_id"] == character_id

    return {"character_id": character_id, "conversation_id": conversation["id"]}


async def _create_character_only(client: AsyncClient, *, name: str = "Мира") -> str:
    """Create a character and return its id."""
    create_character = await client.post(
        "/api/characters",
        json={"name": name, "system_prompt": ""},
    )
    assert create_character.status_code == 201
    return create_character.json()["character"]["id"]


def _style_url(character_id: str, suffix: str = "") -> str:
    return f"/api/characters/{character_id}/style{suffix}"


async def _create_character_message(
    client: AsyncClient,
    *,
    fake_llm: FakeLLMClient,
    user_text: str = "Привет, как настроение?",
    reply_chunks: list[str] | None = None,
) -> dict[str, str]:
    """Create a real character message through the chat flow.

    Returns IDs needed by feedback tests: user message id and character reply id.
    """
    fake_llm.fail_after = None
    fake_llm.chunks = reply_chunks or ["Привет! ", "У меня всё хорошо."]

    ids = await _create_character_and_conversation(client)
    conversation_id = ids["conversation_id"]

    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": user_text},
    )
    assert create_response.status_code == 201
    user_message = create_response.json()["message"]
    assert user_message["role"] == "user"
    assert user_message["status"] == "completed"
    user_message_id = user_message["id"]

    body = await _read_sse_body(client, conversation_id, user_message_id)
    events = _parse_sse_events(body)
    event_names = [name for name, _ in events]
    assert "reply_completed" in event_names
    assert "reply_failed" not in event_names

    completed = next(payload for name, payload in events if name == "reply_completed")
    reply_message_id = completed["reply_message_id"]
    assert isinstance(reply_message_id, str) and reply_message_id
    assert completed["message_id"] == user_message_id

    return {
        "character_id": ids["character_id"],
        "conversation_id": conversation_id,
        "user_message_id": user_message_id,
        "character_message_id": reply_message_id,
    }


def _assert_style_profile_shape(profile: dict[str, Any]) -> None:
    """Assert a style profile payload matches the contract shape."""
    assert STYLE_PROFILE_FIELDS.issubset(profile.keys())
    assert isinstance(profile["character_id"], str) and profile["character_id"]
    assert isinstance(profile["updated_at"], str) and profile["updated_at"]
    assert isinstance(profile["sensitivity_overrides"], dict)
    assert isinstance(profile["half_life_overrides"], dict)

    parameters = profile["parameters"]
    assert isinstance(parameters, dict)
    assert EXPECTED_STYLE_PARAMETERS.issubset(parameters.keys())

    for name in EXPECTED_STYLE_PARAMETERS:
        param = parameters[name]
        assert isinstance(param, dict)
        assert STYLE_PARAMETER_FIELDS.issubset(param.keys())
        assert isinstance(param["value"], (int, float))
        assert isinstance(param["min"], (int, float))
        assert isinstance(param["max"], (int, float))
        assert isinstance(param["default"], (int, float))
        assert param["min"] <= param["value"] <= param["max"]
        assert param["min"] <= param["default"] <= param["max"]


def _assert_applied_change_shape(change: dict[str, Any]) -> None:
    """Assert an applied change entry matches the contract shape."""
    assert STYLE_APPLIED_CHANGE_FIELDS.issubset(change.keys())
    assert isinstance(change["parameter"], str) and change["parameter"]
    assert isinstance(change["reason"], str) and change["reason"]
    # old_value/new_value may be numeric or string/null per schema.
    assert change["old_value"] is None or isinstance(
        change["old_value"], (int, float, str)
    )
    assert change["new_value"] is None or isinstance(
        change["new_value"], (int, float, str)
    )


def _assert_history_event_shape(event: dict[str, Any]) -> None:
    """Assert a style history event matches the contract shape."""
    assert STYLE_HISTORY_EVENT_FIELDS.issubset(event.keys())
    assert isinstance(event["id"], str) and event["id"]
    assert isinstance(event["created_at"], str) and event["created_at"]
    assert isinstance(event["trigger"], str) and event["trigger"]
    assert isinstance(event["reason"], str) and event["reason"]
    assert isinstance(event["parameter"], str) and event["parameter"]
    assert isinstance(event["applied"], bool)
    assert event["message_id"] is None or isinstance(event["message_id"], str)


async def test_get_style_returns_profile_with_corridor_fields(
    client: AsyncClient,
) -> None:
    """GET /api/characters/{id}/style returns current style profile with corridor metadata."""
    character_id = await _create_character_only(client)
    response = await client.get(_style_url(character_id))

    assert response.status_code == 200
    payload = response.json()
    _assert_style_profile_shape(payload)


async def test_post_style_feedback_up_applies_change_and_records_history(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """POST /api/characters/{id}/style/feedback accepts thumbs up for a real character message."""
    ids = await _create_character_message(client, fake_llm=fake_llm)
    character_id = ids["character_id"]
    character_message_id = ids["character_message_id"]

    before = await client.get(_style_url(character_id))
    assert before.status_code == 200
    before_profile = before.json()
    _assert_style_profile_shape(before_profile)

    response = await client.post(
        _style_url(character_id, "/feedback"),
        json={"message_id": character_message_id, "value": "up"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["accepted"] is True
    assert payload["message_id"] == character_message_id
    assert payload["value"] == "up"
    assert isinstance(payload["applied_changes"], list)
    assert len(payload["applied_changes"]) >= 1
    for change in payload["applied_changes"]:
        _assert_applied_change_shape(change)

    assert "profile" in payload
    _assert_style_profile_shape(payload["profile"])

    # At least one parameter should change within corridor for positive feedback.
    changed_params = {change["parameter"] for change in payload["applied_changes"]}
    assert changed_params
    assert changed_params.issubset(EXPECTED_STYLE_PARAMETERS)

    # History must contain an auditable event for this feedback.
    history_response = await client.get(_style_url(character_id, "/history"))
    assert history_response.status_code == 200
    history = history_response.json()
    assert set(history.keys()) == {"items", "total"}
    assert isinstance(history["items"], list)
    assert isinstance(history["total"], int)
    assert history["total"] >= 1

    matching = [
        event
        for event in history["items"]
        if event.get("message_id") == character_message_id
        and event.get("trigger") == "feedback_positive"
    ]
    assert matching, "expected an auditable feedback_positive history event"
    for event in matching:
        _assert_history_event_shape(event)
        assert event["applied"] is True
        assert isinstance(event["reason"], str) and event["reason"]


async def test_post_style_feedback_down_is_accepted(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """POST /api/characters/{id}/style/feedback accepts thumbs down for a character message."""
    ids = await _create_character_message(
        client,
        fake_llm=fake_llm,
        user_text="Расскажи что-нибудь смешное",
        reply_chunks=["Шутка ", "дня!"],
    )
    character_id = ids["character_id"]

    response = await client.post(
        _style_url(character_id, "/feedback"),
        json={"message_id": ids["character_message_id"], "value": "down"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["accepted"] is True
    assert payload["message_id"] == ids["character_message_id"]
    assert payload["value"] == "down"
    assert isinstance(payload["applied_changes"], list)
    _assert_style_profile_shape(payload["profile"])

    history_response = await client.get(_style_url(character_id, "/history"))
    assert history_response.status_code == 200
    history_items = history_response.json()["items"]
    assert any(
        event.get("message_id") == ids["character_message_id"]
        and event.get("trigger") == "feedback_negative"
        for event in history_items
    )


async def test_post_style_feedback_unknown_message_returns_404(
    client: AsyncClient,
) -> None:
    """POST /api/characters/{id}/style/feedback returns 404 for an unknown message id."""
    character_id = await _create_character_only(client)
    response = await client.post(
        _style_url(character_id, "/feedback"),
        json={"message_id": "00000000-0000-0000-0000-000000000000", "value": "up"},
    )

    assert response.status_code == 404


async def test_post_style_feedback_non_character_message_returns_404(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """POST /api/characters/{id}/style/feedback rejects a user message (not a character response)."""
    ids = await _create_character_message(client, fake_llm=fake_llm)

    response = await client.post(
        _style_url(ids["character_id"], "/feedback"),
        json={"message_id": ids["user_message_id"], "value": "up"},
    )

    assert response.status_code == 404


async def test_post_style_feedback_invalid_value_returns_422(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """POST /api/characters/{id}/style/feedback returns 422 for an invalid feedback value."""
    ids = await _create_character_message(client, fake_llm=fake_llm)

    response = await client.post(
        _style_url(ids["character_id"], "/feedback"),
        json={"message_id": ids["character_message_id"], "value": "sideways"},
    )

    assert response.status_code == 422


async def test_post_style_request_applies_changes_and_records_auditable_history(
    client: AsyncClient,
) -> None:
    """POST /api/characters/{id}/style/requests applies supported explicit style request."""
    character_id = await _create_character_only(client)
    request_text = "Пожалуйста, отвечай короче и без шуток"

    before = await client.get(_style_url(character_id))
    assert before.status_code == 200
    before_profile = before.json()
    before_verbosity = before_profile["parameters"]["verbosity"]["value"]
    before_humor = before_profile["parameters"]["humor"]["value"]

    response = await client.post(
        _style_url(character_id, "/requests"),
        json={"text": request_text},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["accepted"] is True
    assert payload["request_text"] == request_text
    assert isinstance(payload["applied_changes"], list)
    assert len(payload["applied_changes"]) >= 1

    for change in payload["applied_changes"]:
        _assert_applied_change_shape(change)

    changed_parameters = {change["parameter"] for change in payload["applied_changes"]}
    assert "verbosity" in changed_parameters
    assert "humor" in changed_parameters
    assert changed_parameters.issubset(EXPECTED_STYLE_PARAMETERS)

    profile = payload["profile"]
    _assert_style_profile_shape(profile)

    # Explicit request should move verbosity/humor toward the asked direction.
    after_verbosity = profile["parameters"]["verbosity"]["value"]
    after_humor = profile["parameters"]["humor"]["value"]
    assert after_verbosity <= before_verbosity
    assert after_humor <= before_humor

    # The changes should be auditable in history.
    history_response = await client.get(
        _style_url(character_id, "/history"),
        params={"limit": 50, "offset": 0},
    )
    assert history_response.status_code == 200
    history = history_response.json()
    assert set(history.keys()) == {"items", "total"}
    assert history["total"] >= 1

    matching = [
        event
        for event in history["items"]
        if event.get("trigger") == "explicit_request"
        and request_text in (event.get("reason") or "")
    ]
    assert matching, "expected auditable explicit_request history events"
    for event in matching:
        _assert_history_event_shape(event)
        assert event["parameter"] in {
            "verbosity",
            "humor",
            "initiative",
            "formality",
            "topic_focus",
            "*",
        }
        # applied may be true for actual changes; reason should mention request intent.
        assert isinstance(event["reason"], str) and event["reason"]


async def test_post_style_request_unsupported_is_noop_but_auditable(
    client: AsyncClient,
) -> None:
    """Unsupported/ambiguous explicit request is a transparent no-op (MVP contract)."""
    character_id = await _create_character_only(client)
    request_text = "Будь собой, пожалуйста"

    before = await client.get(_style_url(character_id))
    assert before.status_code == 200
    before_profile = before.json()

    response = await client.post(
        _style_url(character_id, "/requests"),
        json={"text": request_text},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["accepted"] is True
    assert payload["request_text"] == request_text
    assert payload["applied_changes"] == []
    _assert_style_profile_shape(payload["profile"])

    # No-op should not corrupt style values.
    after_profile = payload["profile"]
    for name in EXPECTED_STYLE_PARAMETERS:
        assert (
            after_profile["parameters"][name]["value"]
            == before_profile["parameters"][name]["value"]
        )

    # Preferred MVP: auditable no-op event recorded.
    history_response = await client.get(_style_url(character_id, "/history"))
    assert history_response.status_code == 200
    history_items = history_response.json()["items"]
    noop_events = [
        event
        for event in history_items
        if event.get("trigger") == "explicit_request"
        and request_text in (event.get("reason") or "")
    ]
    assert noop_events, "expected an auditable no-op explicit_request history event"
    assert any(event.get("applied") is False for event in noop_events)


async def test_style_history_is_newest_first_and_reflects_feedback_and_requests(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """GET /api/characters/{id}/style/history returns newest-first auditable events."""
    ids = await _create_character_message(
        client,
        fake_llm=fake_llm,
        user_text="Проверка истории стиля",
        reply_chunks=["Хорошо, ", "проверяем."],
    )
    character_id = ids["character_id"]

    feedback_response = await client.post(
        _style_url(character_id, "/feedback"),
        json={"message_id": ids["character_message_id"], "value": "up"},
    )
    assert feedback_response.status_code == 200

    request_text = "Отвечай подробнее"
    request_response = await client.post(
        _style_url(character_id, "/requests"),
        json={"text": request_text},
    )
    assert request_response.status_code == 200
    assert request_response.json()["accepted"] is True

    history_response = await client.get(_style_url(character_id, "/history"), params={"limit": 50})
    assert history_response.status_code == 200
    history = history_response.json()
    assert set(history.keys()) == {"items", "total"}
    assert isinstance(history["total"], int)
    assert history["total"] >= 2
    assert isinstance(history["items"], list)
    assert len(history["items"]) >= 2

    for event in history["items"]:
        _assert_history_event_shape(event)

    # Newest-first ordering by created_at.
    created_ats = [event["created_at"] for event in history["items"]]
    assert created_ats == sorted(created_ats, reverse=True)

    triggers = [event["trigger"] for event in history["items"]]
    assert "feedback_positive" in triggers
    assert "explicit_request" in triggers

    # The explicit request should be present and auditable.
    assert any(
        event["trigger"] == "explicit_request" and request_text in event["reason"]
        for event in history["items"]
    )


@asynccontextmanager
async def _client_bound_to_session_factory(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    fake_llm: FakeLLMClient,
    settings: Settings,
) -> AsyncIterator[AsyncClient]:
    """Build an ASGI client bound to an existing session factory (restart-safe)."""
    from app.dependencies import get_db, get_llm_client, get_settings
    from app.main import create_app

    application = create_app()

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    def override_get_llm_client() -> FakeLLMClient:
        return fake_llm

    def override_get_settings() -> Settings:
        return settings

    application.dependency_overrides[get_db] = override_get_db
    application.dependency_overrides[get_llm_client] = override_get_llm_client
    application.dependency_overrides[get_settings] = override_get_settings

    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    application.dependency_overrides.clear()


async def test_style_history_limit_offset_returns_newest_first_window(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """T024: history supports newest-first ordering with limit/offset pagination."""
    ids = await _create_character_message(
        client,
        fake_llm=fake_llm,
        user_text="Пагинация истории стиля",
        reply_chunks=["Ок, ", "проверяем пагинацию."],
    )
    character_id = ids["character_id"]

    feedback_response = await client.post(
        _style_url(character_id, "/feedback"),
        json={"message_id": ids["character_message_id"], "value": "up"},
    )
    assert feedback_response.status_code == 200

    first_request = "Отвечай подробнее"
    second_request = "Пожалуйста, отвечай короче и без шуток"
    for request_text in (first_request, second_request):
        response = await client.post(
            _style_url(character_id, "/requests"),
            json={"text": request_text},
        )
        assert response.status_code == 200
        assert response.json()["accepted"] is True

    full_history_response = await client.get(
        _style_url(character_id, "/history"), params={"limit": 50}
    )
    assert full_history_response.status_code == 200
    full_history = full_history_response.json()
    assert set(full_history.keys()) == {"items", "total"}
    assert isinstance(full_history["total"], int)
    assert full_history["total"] >= 3
    assert isinstance(full_history["items"], list)
    assert len(full_history["items"]) >= 3

    full_items = full_history["items"]
    for event in full_items:
        _assert_history_event_shape(event)

    created_ats = [event["created_at"] for event in full_items]
    assert created_ats == sorted(created_ats, reverse=True)

    first_page_response = await client.get(
        _style_url(character_id, "/history"),
        params={"limit": 1, "offset": 0},
    )
    second_page_response = await client.get(
        _style_url(character_id, "/history"),
        params={"limit": 1, "offset": 1},
    )
    assert first_page_response.status_code == 200
    assert second_page_response.status_code == 200

    first_page = first_page_response.json()
    second_page = second_page_response.json()
    assert first_page["total"] == full_history["total"]
    assert second_page["total"] == full_history["total"]
    assert len(first_page["items"]) == 1
    assert len(second_page["items"]) == 1

    first_item = first_page["items"][0]
    second_item = second_page["items"][0]
    _assert_history_event_shape(first_item)
    _assert_history_event_shape(second_item)

    # Newest-first window: offset 0 is the newest event, offset 1 the next one.
    assert first_item["id"] == full_items[0]["id"]
    assert second_item["id"] == full_items[1]["id"]
    assert first_item["created_at"] >= second_item["created_at"]
    assert first_item["id"] != second_item["id"]


async def test_post_style_reset_restores_defaults_clears_overrides_and_records_event(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """T024: reset restores defaults, clears s_i/h_i overrides, records reset event.

    Also verifies B_i is not exposed/mutable through the style profile contract.
    """
    character_id = await _create_character_only(client)
    before = await client.get(_style_url(character_id))
    assert before.status_code == 200
    before_profile = before.json()
    _assert_style_profile_shape(before_profile)

    defaults = {
        name: param["default"] for name, param in before_profile["parameters"].items()
    }

    # Move style away from defaults so reset has observable effect.
    ids = await _create_character_message(
        client,
        fake_llm=fake_llm,
        user_text="Сделай стиль другим",
        reply_chunks=["Хорошо, ", "меняю стиль."],
    )
    # Feedback/request for a real message targets the message's character.
    message_character_id = ids["character_id"]
    feedback_response = await client.post(
        _style_url(message_character_id, "/feedback"),
        json={"message_id": ids["character_message_id"], "value": "up"},
    )
    assert feedback_response.status_code == 200

    request_response = await client.post(
        _style_url(message_character_id, "/requests"),
        json={"text": "Пожалуйста, отвечай короче и без шуток"},
    )
    assert request_response.status_code == 200
    request_payload = request_response.json()
    assert request_payload["accepted"] is True
    assert len(request_payload["applied_changes"]) >= 1

    changed_profile = request_payload["profile"]
    _assert_style_profile_shape(changed_profile)
    assert any(
        changed_profile["parameters"][name]["value"] != defaults[name]
        for name in EXPECTED_STYLE_PARAMETERS
    )

    reset_response = await client.post(_style_url(message_character_id, "/reset"))

    assert reset_response.status_code == 200
    reset_payload = reset_response.json()
    assert reset_payload["reset"] is True
    assert set(reset_payload.keys()) == {"reset", "profile", "event"}

    reset_profile = reset_payload["profile"]
    _assert_style_profile_shape(reset_profile)
    assert reset_profile["sensitivity_overrides"] == {}
    assert reset_profile["half_life_overrides"] == {}

    # B_i is not part of style API and must not appear as a mutable/exposed field.
    assert "baseline" not in reset_profile
    assert "baselines" not in reset_profile
    assert "B_i" not in reset_profile
    assert set(reset_profile["parameters"].keys()) == EXPECTED_STYLE_PARAMETERS
    for name in EXPECTED_STYLE_PARAMETERS:
        assert "baseline" not in reset_profile["parameters"][name]
        assert reset_profile["parameters"][name]["value"] == defaults[name]
        assert reset_profile["parameters"][name]["default"] == defaults[name]

    event = reset_payload["event"]
    assert event["trigger"] == "reset"
    assert event["reason"] == "Сброс адаптации пользователем"
    assert event["applied"] is True

    after = await client.get(_style_url(message_character_id))
    assert after.status_code == 200
    after_profile = after.json()
    _assert_style_profile_shape(after_profile)
    assert after_profile["sensitivity_overrides"] == {}
    assert after_profile["half_life_overrides"] == {}
    for name in EXPECTED_STYLE_PARAMETERS:
        assert after_profile["parameters"][name]["value"] == defaults[name]

    history_response = await client.get(
        _style_url(message_character_id, "/history"), params={"limit": 50}
    )
    assert history_response.status_code == 200
    history = history_response.json()
    reset_events = [item for item in history["items"] if item.get("trigger") == "reset"]
    assert reset_events, "expected a reset event recorded in style history"
    newest_reset = reset_events[0]
    _assert_history_event_shape(newest_reset)
    assert newest_reset["applied"] is True
    assert newest_reset["reason"] == "Сброс адаптации пользователем"


async def test_style_profile_and_history_persist_across_restart(
    session_factory: async_sessionmaker[AsyncSession],
    test_settings: Settings,
    fake_llm: FakeLLMClient,
) -> None:
    """T025: profile and history remain available after app/session restart."""
    request_text = "Пожалуйста, отвечай короче и без шуток"

    async with _client_bound_to_session_factory(
        session_factory,
        fake_llm=fake_llm,
        settings=test_settings,
    ) as first_client:
        ids = await _create_character_message(
            first_client,
            fake_llm=fake_llm,
            user_text="Сохрани стиль после перезапуска",
            reply_chunks=["Сохраняю ", "контекст."],
        )
        character_id = ids["character_id"]

        before = await first_client.get(_style_url(character_id))
        assert before.status_code == 200
        before_profile = before.json()
        _assert_style_profile_shape(before_profile)

        feedback_response = await first_client.post(
            _style_url(character_id, "/feedback"),
            json={"message_id": ids["character_message_id"], "value": "up"},
        )
        assert feedback_response.status_code == 200

        request_response = await first_client.post(
            _style_url(character_id, "/requests"),
            json={"text": request_text},
        )
        assert request_response.status_code == 200
        request_payload = request_response.json()
        assert request_payload["accepted"] is True
        assert len(request_payload["applied_changes"]) >= 1

        profile_after_changes = request_payload["profile"]
        _assert_style_profile_shape(profile_after_changes)

        history_response = await first_client.get(
            _style_url(character_id, "/history"),
            params={"limit": 50, "offset": 0},
        )
        assert history_response.status_code == 200
        history_before_restart = history_response.json()
        assert history_before_restart["total"] >= 2
        assert len(history_before_restart["items"]) >= 2

    # New app/client bound to the same persisted DB simulates process restart.
    async with _client_bound_to_session_factory(
        session_factory,
        fake_llm=fake_llm,
        settings=test_settings,
    ) as restarted_client:
        profile_response = await restarted_client.get(_style_url(character_id))
        assert profile_response.status_code == 200
        restarted_profile = profile_response.json()
        _assert_style_profile_shape(restarted_profile)

        for name in EXPECTED_STYLE_PARAMETERS:
            assert (
                restarted_profile["parameters"][name]["value"]
                == (profile_after_changes["parameters"][name]["value"])
            )

        # Overlays/default bounds remain readable after restart.
        assert (
            restarted_profile["sensitivity_overrides"]
            == (profile_after_changes["sensitivity_overrides"])
        )
        assert (
            restarted_profile["half_life_overrides"]
            == (profile_after_changes["half_life_overrides"])
        )

        history_response = await restarted_client.get(
            _style_url(character_id, "/history"),
            params={"limit": 50, "offset": 0},
        )
        assert history_response.status_code == 200
        restarted_history = history_response.json()
        assert restarted_history["total"] == history_before_restart["total"]
        assert len(restarted_history["items"]) == len(history_before_restart["items"])

        restarted_ids = [event["id"] for event in restarted_history["items"]]
        before_ids = [event["id"] for event in history_before_restart["items"]]
        assert restarted_ids == before_ids

        for event in restarted_history["items"]:
            _assert_history_event_shape(event)

        assert any(
            event["trigger"] == "explicit_request"
            and request_text in (event.get("reason") or "")
            for event in restarted_history["items"]
        )
        assert any(
            event["trigger"] in {"feedback_positive", "feedback_negative"}
            for event in restarted_history["items"]
        )
