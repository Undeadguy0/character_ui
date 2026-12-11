"""Integration: persona/meta prompt uses selected character (US2 / T019).

Verifies that the conversation-scoped chat path builds the LLM prompt from the
selected character profile (name/backstory/lore/friends), not a hardcoded
default persona. The fake LLM captures the prompt messages for assertions.

This test is expected to fail until conversation-scoped chat endpoints and
prompt composition (T020-T023) are implemented.
"""

from __future__ import annotations

import json
from typing import Any

from httpx import AsyncClient

from tests.conftest import FakeLLMClient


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


async def _read_sse_body(client: AsyncClient, stream_url: str) -> str:
    """Consume an SSE reply stream and return the raw body text."""
    async with client.stream("GET", stream_url) as stream_response:
        assert stream_response.status_code == 200
        content_type = stream_response.headers.get("content-type", "")
        assert "text/event-stream" in content_type
        body = ""
        async for text in stream_response.aiter_text():
            body += text
    return body


def _system_texts(calls: list[list[dict[str, Any]]]) -> list[str]:
    """Return system message contents from the first captured LLM call."""
    assert calls, "expected at least one LLM call"
    return [
        str(message.get("content", ""))
        for message in calls[0]
        if message.get("role") == "system"
    ]


def _all_prompt_text(calls: list[list[dict[str, Any]]]) -> str:
    """Flatten the first captured prompt into a single searchable string."""
    assert calls, "expected at least one LLM call"
    return "\n".join(str(message.get("content", "")) for message in calls[0])


async def test_persona_prompt_uses_selected_character_name_bio_friends(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """Selected character meta reaches the LLM prompt for "Как тебя зовут?"."""
    fake_llm.chunks = ["Меня зовут Алиса."]

    character_payload = {
        "name": "Алиса",
        "system_prompt": "",
        "backstory": "Биография Алисы: выросла в портовом городе и любит море.",
        "lore": "Лор Алисы: ведёт дневник путешествий и коллекционирует карты.",
        "city": "Калининград",
        "country": "Россия",
        "friends": [
            {
                "name": "Борис",
                "relationship": "старый друг",
                "notes": "инженер, любит чай с бергамотом",
            }
        ],
    }

    create_character = await client.post("/api/characters", json=character_payload)
    assert create_character.status_code == 201
    character = create_character.json()["character"]
    character_id = character["id"]
    assert character["name"] == "Алиса"
    assert character["backstory"] == character_payload["backstory"]
    assert character["lore"] == character_payload["lore"]
    assert character["city"] == "Калининград"
    assert character["country"] == "Россия"
    assert len(character["friends"]) == 1
    assert character["friends"][0]["name"] == "Борис"
    assert character["friends"][0]["relationship"] == "старый друг"

    create_conversation = await client.post(
        f"/api/characters/{character_id}/conversations",
        json={"title": "Знакомство"},
    )
    assert create_conversation.status_code == 201
    conversation = create_conversation.json()["conversation"]
    assert conversation["character_id"] == character_id
    conversation_id = conversation["id"]

    send_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Как тебя зовут?"},
    )
    assert send_response.status_code == 201
    user_message = send_response.json()["message"]
    assert user_message["role"] == "user"
    assert user_message["content"] == "Как тебя зовут?"
    message_id = user_message["id"]

    stream_url = (
        f"/api/conversations/{conversation_id}/messages/{message_id}/reply/stream"
    )
    body = await _read_sse_body(client, stream_url)
    events = _parse_sse_events(body)
    event_names = [name for name, _ in events]

    assert event_names[0] == "reply_started"
    assert event_names[-1] == "reply_completed"
    completed = events[-1][1]
    assert completed["content"] == "Меня зовут Алиса."
    assert completed["message_id"] == message_id

    # The fake LLM must have been called once for the reply generation.
    assert len(fake_llm.calls) == 1
    prompt = fake_llm.calls[0]
    assert isinstance(prompt, list)
    assert prompt, "prompt messages must not be empty"

    # The actual user question must be present.
    user_contents = [
        str(message.get("content", ""))
        for message in prompt
        if message.get("role") == "user"
    ]
    assert any("Как тебя зовут?" in content for content in user_contents)

    all_text = _all_prompt_text(fake_llm.calls)
    system_texts = _system_texts(fake_llm.calls)
    meta_blocks = [text for text in system_texts if "Персонаж:" in text]

    # Persona/meta must identify the selected character, not a hardcoded default.
    assert meta_blocks, "expected a system meta block containing 'Персонаж:'"
    meta_text = "\n".join(meta_blocks)
    assert "Имя: Алиса" in meta_text
    assert "Биография Алисы" in meta_text
    assert "Лор Алисы" in meta_text
    assert "Калининград" in meta_text
    assert "Россия" in meta_text
    assert "Борис" in meta_text
    assert "старый друг" in meta_text

    # The prompt should include the instruction from the prompt contract.
    assert "от лица этого персонажа" in meta_text

    # Selected character identity must be present; hardcoded default names must not
    # be used as the active character identity.
    assert "Алиса" in all_text
    assert "Имя: Мира" not in all_text
    assert "Имя: Персонаж" not in all_text
