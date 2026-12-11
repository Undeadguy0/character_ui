"""Integration tests for character memory flow (feature 003/008).

Covers:
- T012 (US1): extract-store-use flow and bounded prompt context.
- T020 (US2): extraction/summarization failure safety.
- T025/T026 (US3/008): memory list/delete API by character context,
  prompt exclusion after delete, character-scope visibility across chats
  of the same character, and isolation across characters.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from app.models.memory import ConversationSummary, MemoryFact, MemorySubjectType
from app.models.message import Message, MessageRole, MessageStatus
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.conftest import (
    FakeLLMClient,
    make_conversation_summary_payload,
    make_fact_extraction_payload,
    wait_for_background_tasks,
)

DEFAULT_CHARACTER_ID = "default"


async def _bootstrap_conversation_for_default_character(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> tuple[str, str]:
    """Create a conversation for the legacy default character.

    Returns (character_id, conversation_id). Uses DEFAULT_CHARACTER_ID so tests
    that exercise migrated default data can keep a stable character context.
    """
    from app.services.character_bootstrap import ensure_default_character

    async with session_factory() as session:
        await ensure_default_character(session)

    conv_resp = await client.post(
        f"/api/characters/{DEFAULT_CHARACTER_ID}/conversations",
        json={"title": "Тест"},
    )
    assert conv_resp.status_code == 201
    return DEFAULT_CHARACTER_ID, conv_resp.json()["conversation"]["id"]


async def _create_character_with_conversation(
    client: AsyncClient,
    *,
    name: str,
    title: str = "Чат",
) -> tuple[str, str]:
    """Create a character and one conversation, returning their IDs."""
    char_resp = await client.post(
        "/api/characters",
        json={"name": name},
    )
    assert char_resp.status_code == 201
    character_id = str(char_resp.json()["character"]["id"])

    conv_resp = await client.post(
        f"/api/characters/{character_id}/conversations",
        json={"title": title},
    )
    assert conv_resp.status_code == 201
    conversation_id = str(conv_resp.json()["conversation"]["id"])
    return character_id, conversation_id


def _memory_facts_url(character_id: str, *, limit: int | None = None) -> str:
    """Build the character-scoped memory facts collection URL."""
    url = f"/api/characters/{character_id}/memory/facts"
    if limit is not None:
        return f"{url}?limit={limit}"
    return url


def _memory_fact_url(character_id: str, fact_id: str) -> str:
    """Build the character-scoped memory fact item URL."""
    return f"/api/characters/{character_id}/memory/facts/{fact_id}"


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


async def _send_message_and_complete_reply(
    client: AsyncClient,
    *,
    conversation_id: str,
    content: str,
) -> tuple[str, str, list[tuple[str, dict[str, Any]]]]:
    """Send a user message, consume SSE reply, and return ids/events.

    Returns:
        Tuple of (user_message_id, reply_message_id, parsed_sse_events).
    """
    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": content},
    )
    assert create_response.status_code == 201
    user_message_id = str(create_response.json()["message"]["id"])

    body = await _read_sse_body(client, conversation_id, user_message_id)
    events = _parse_sse_events(body)
    event_names = [name for name, _ in events]
    assert "reply_completed" in event_names, event_names

    completed = next(payload for name, payload in events if name == "reply_completed")
    reply_message_id = str(completed["reply_message_id"])
    return user_message_id, reply_message_id, events


def _install_generate_chat(
    fake_llm: FakeLLMClient,
    *,
    extraction_payload: Mapping[str, Any] | None = None,
    summary_payload: Mapping[str, Any] | None = None,
) -> list[list[dict[str, Any]]]:
    """Attach a ``generate_chat`` method to FakeLLMClient for memory LLM calls.

    Feature 003 memory processing may use ``generate_chat`` (non-streaming) for
    fact extraction and summary refresh. The real FakeLLMClient only implements
    ``stream_chat``; this helper makes the fake compatible with both.

    Returns:
        Recorded generate_chat call message lists.
    """
    calls: list[list[dict[str, Any]]] = []
    extraction = extraction_payload or make_fact_extraction_payload()
    summary = summary_payload or make_conversation_summary_payload()

    async def _generate_chat(
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> str:
        del model
        recorded = [dict(item) for item in messages]
        calls.append(recorded)
        joined = "\n".join(str(item.get("content", "")) for item in recorded).lower()

        # Heuristic routing for TDD/future implementation compatibility.
        if "facts" in joined and "subject_type" in joined:
            return json.dumps(extraction, ensure_ascii=False)
        if "summary_text" in joined or "свод" in joined or "summary" in joined:
            return json.dumps(summary, ensure_ascii=False)

        # Safe fallback: prefer extraction-shaped payload.
        return json.dumps(extraction, ensure_ascii=False)

    fake_llm.generate_chat = _generate_chat  # type: ignore[attr-defined]
    fake_llm.generate_chat_calls = calls  # type: ignore[attr-defined]
    return calls


async def _seed_old_history_messages(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    conversation_id: str,
    count: int,
) -> list[str]:
    """Insert old completed messages to make full-history leakage detectable.

    The seeded messages have distinctive content markers. Tests can assert that
    early markers are absent from the bounded prompt window.
    """
    now = datetime.now(UTC)
    seeded_ids: list[str] = []
    async with session_factory() as session:
        for index in range(count):
            role = MessageRole.USER if index % 2 == 0 else MessageRole.CHARACTER
            msg = Message(
                role=role,
                content=f"OLD_HISTORY_{index:02d} уникальный маркер истории",
                status=MessageStatus.COMPLETED,
                conversation_id=conversation_id,
                created_at=now - timedelta(minutes=60, seconds=(count - index)),
            )
            session.add(msg)
            await session.flush()
            seeded_ids.append(msg.id)
        await session.commit()
    return seeded_ids


async def _list_active_memory_facts(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    character_id: str | None = None,
) -> list[MemoryFact]:
    """Load active memory facts from DB (test assertion helper)."""
    async with session_factory() as session:
        stmt = (
            select(MemoryFact)
            .where(MemoryFact.is_active.is_(True))
            .order_by(MemoryFact.created_at.asc())
        )
        if character_id is not None:
            stmt = stmt.where(MemoryFact.character_id == character_id)
        result = await session.scalars(stmt)
        return list(result.all())


async def _list_conversation_summaries(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    character_id: str | None = None,
) -> list[ConversationSummary]:
    """Load conversation summaries from DB (test assertion helper)."""
    async with session_factory() as session:
        stmt = select(ConversationSummary).order_by(
            ConversationSummary.created_at.asc()
        )
        if character_id is not None:
            stmt = stmt.where(ConversationSummary.character_id == character_id)
        result = await session.scalars(stmt)
        return list(result.all())


def _all_prompt_text(calls: Sequence[Sequence[Mapping[str, Any]]]) -> str:
    """Flatten captured LLM prompt messages into one searchable text blob."""
    parts: list[str] = []
    for call in calls:
        for message in call:
            parts.append(str(message.get("role", "")))
            parts.append(str(message.get("content", "")))
    return "\n".join(parts)


async def test_extract_store_use_flow_includes_relevant_fact_not_full_history(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """T012/US1: extracted fact is stored and used in later prompt context.

    Flow:
    1. User shares a stable fact in chat.
    2. Reply is generated (mocked LLM) and memory background processing completes.
    3. A memory fact is stored in DB.
    4. On a later related exchange, prompt context includes the relevant fact and
       memory/summary block, while old raw history outside the bounded recent
       window is not injected.

    This is a TDD test for feature 003 US1. It may fail until T013-T017 are
    implemented.
    """
    character_id, conversation_id = await _bootstrap_conversation_for_default_character(
        client,
        session_factory,
    )

    # Prepare fake LLM: first/second replies + extraction/summary JSON responses.
    fake_llm.chunks = ["Приятно познакомиться, Алексей!"]
    extraction_payload = make_fact_extraction_payload(
        fact_overrides={
            "subject_type": "user",
            "subject_name": "Алексей",
            "fact_key": "favorite_color",
            "content": "Любимый цвет пользователя: синий",
            "importance": 0.9,
            "confidence": 0.95,
        }
    )
    summary_payload = make_conversation_summary_payload(
        summary_text=(
            "Пользователь представился как Алексей и сообщил, что любит синий цвет."
        )
    )
    _install_generate_chat(
        fake_llm,
        extraction_payload=extraction_payload,
        summary_payload=summary_payload,
    )

    # Seed old history so "no full raw history by default" is observable.
    seeded_ids = await _seed_old_history_messages(
        session_factory,
        conversation_id=conversation_id,
        count=12,
    )
    assert len(seeded_ids) == 12

    # 1) User shares a stable fact.
    _user_msg_id, _reply_id, first_events = await _send_message_and_complete_reply(
        client,
        conversation_id=conversation_id,
        content="Меня зовут Алексей, мой любимый цвет синий.",
    )
    assert first_events[-1][0] == "reply_completed"

    # 2) Let post-reply memory processing finish (US1 uses async background task).
    await wait_for_background_tasks(timeout=2.0)

    # 3) Fact is stored in DB (does not depend on memory API / T028).
    facts = await _list_active_memory_facts(session_factory, character_id=character_id)
    assert facts, "Expected at least one extracted memory fact to be stored"
    assert any(
        fact.character_id == character_id
        and fact.subject_type.value == "user"
        and ("алекс" in fact.subject_name.lower() or "алекс" in fact.content.lower())
        and "син" in fact.content.lower()
        for fact in facts
    ), [f"{f.subject_type}:{f.subject_name}:{f.content}" for f in facts]

    summaries = await _list_conversation_summaries(
        session_factory, character_id=character_id
    )
    # Summary storage is part of US1 flow; allow empty if implementation stores
    # summary differently, but prefer a real summary row when present.
    if summaries:
        assert any("алекс" in item.summary_text.lower() for item in summaries)

    # 4) Later related exchange should use memory context, not full raw history.
    fake_llm.chunks = ["Кажется, тебе нравится синий цвет."]
    (
        _later_user_id,
        _later_reply_id,
        later_events,
    ) = await _send_message_and_complete_reply(
        client,
        conversation_id=conversation_id,
        content="Напомни, какой цвет мне нравится?",
    )
    assert later_events[-1][0] == "reply_completed"
    await wait_for_background_tasks(timeout=2.0)

    assert fake_llm.calls, "Expected LLM stream_chat calls to be recorded"
    last_prompt = fake_llm.calls[-1]
    prompt_text = _all_prompt_text([last_prompt]).lower()

    # Relevant fact and memory/summary block are present.
    assert "память персонажа" in prompt_text
    assert "краткое содержание прошлых разговоров" in prompt_text
    assert "син" in prompt_text
    assert "алекс" in prompt_text

    # No full raw history by default: earliest seeded markers fall outside the
    # bounded recent window (default max history is 10 messages).
    assert "old_history_00" not in prompt_text
    assert "old_history_01" not in prompt_text
    assert "old_history_02" not in prompt_text

    # Recent-window bound: only recent history + current user message are passed
    # as non-system conversation messages.
    non_system_messages = [
        msg for msg in last_prompt if str(msg.get("role", "")) != "system"
    ]
    assert len(non_system_messages) <= 11


async def test_memory_extraction_failure_does_not_block_reply_or_corrupt_memory(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """T020/US2: memory LLM failure must not block reply or corrupt facts.

    Scenario:
    - Seed one valid active memory fact.
    - Force memory extraction/summarization generate_chat call to fail with a
      timeout-like error (exception path). Invalid JSON/500-like failures are
      handled by the same safe no-op memory path.
    - Send a normal chat message through the API.

    Expected:
    - Reply SSE completes (reply_completed present), no 500.
    - Seeded memory fact remains unchanged (not corrupted/deleted/overwritten).
    """
    character_id, conversation_id = await _bootstrap_conversation_for_default_character(
        client,
        session_factory,
    )
    now = datetime.now(UTC)
    seeded_fact_id = "fact-seeded-t020"
    async with session_factory() as session:
        session.add(
            MemoryFact(
                id=seeded_fact_id,
                character_id=character_id,
                subject_type=MemorySubjectType.USER,
                subject_name="Алексей",
                fact_key="favorite_color",
                content="Любимый цвет пользователя: синий",
                importance=0.9,
                confidence=0.95,
                source_message_id=None,
                is_active=True,
                created_at=now,
                updated_at=now,
                last_seen_at=now,
            )
        )
        await session.commit()

    # Main reply generation still works.
    fake_llm.chunks = ["Отлично, я тебя понял."]

    # Memory post-processing fails (timeout-like). MemoryService must swallow it.
    async def _failing_generate_chat(
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> str:
        del messages, model
        raise TimeoutError("memory extraction timed out")

    fake_llm.generate_chat = _failing_generate_chat  # type: ignore[attr-defined]

    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Напомни, что ты обо мне знаешь?"},
    )
    assert create_response.status_code == 201
    user_message_id = str(create_response.json()["message"]["id"])

    body = await _read_sse_body(client, conversation_id, user_message_id)
    events = _parse_sse_events(body)
    event_names = [name for name, _ in events]

    assert "reply_completed" in event_names, event_names
    assert "reply_failed" not in event_names, event_names
    completed = next(payload for name, payload in events if name == "reply_completed")
    assert completed["content"] == "Отлично, я тебя понял."

    # Give background memory task a chance to run and (safely) fail.
    await wait_for_background_tasks(timeout=2.0)

    async with session_factory() as session:
        result = await session.scalars(
            select(MemoryFact).where(MemoryFact.character_id == character_id)
        )
        facts = list(result.all())

    assert len(facts) == 1
    fact = facts[0]
    assert fact.id == seeded_fact_id
    assert fact.is_active is True
    assert fact.subject_type == MemorySubjectType.USER
    assert fact.subject_name == "Алексей"
    assert fact.fact_key == "favorite_color"
    assert fact.content == "Любимый цвет пользователя: синий"
    assert fact.importance == 0.9
    assert fact.confidence == 0.95
    assert fact.source_message_id is None

    def _as_utc(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)

    assert _as_utc(fact.created_at) == _as_utc(now)
    assert _as_utc(fact.updated_at) == _as_utc(now)
    assert _as_utc(fact.last_seen_at) == _as_utc(now)


async def _seed_memory_fact(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    fact_id: str,
    character_id: str = DEFAULT_CHARACTER_ID,
    subject_type: MemorySubjectType = MemorySubjectType.USER,
    subject_name: str = "Алексей",
    fact_key: str = "favorite_color",
    content: str = "Любимый цвет пользователя: синий",
    importance: float = 0.9,
    confidence: float | None = 0.95,
    is_active: bool = True,
    source_message_id: str | None = None,
    created_at: datetime | None = None,
    updated_at: datetime | None = None,
    last_seen_at: datetime | None = None,
) -> MemoryFact:
    """Insert a memory fact row for API/prompt integration tests."""
    now = datetime.now(UTC)
    fact = MemoryFact(
        id=fact_id,
        character_id=character_id,
        subject_type=subject_type,
        subject_name=subject_name,
        fact_key=fact_key,
        content=content,
        importance=importance,
        confidence=confidence,
        source_message_id=source_message_id,
        is_active=is_active,
        created_at=created_at or now,
        updated_at=updated_at or now,
        last_seen_at=last_seen_at or now,
    )
    async with session_factory() as session:
        session.add(fact)
        await session.commit()
    return fact


async def test_memory_api_list_and_delete_returns_contract_items_and_404(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """T025/US3: character-scoped memory list/delete contract (204/404)."""
    (
        character_id,
        _conversation_id,
    ) = await _bootstrap_conversation_for_default_character(
        client,
        session_factory,
    )
    older = datetime.now(UTC) - timedelta(minutes=5)
    newer = datetime.now(UTC)

    await _seed_memory_fact(
        session_factory,
        fact_id="fact-t025-older",
        character_id=character_id,
        subject_name="Алексей",
        fact_key="city",
        content="Пользователь живёт в Калининграде",
        importance=0.7,
        source_message_id="msg-t025-1",
        created_at=older,
        updated_at=older,
        last_seen_at=older,
    )
    await _seed_memory_fact(
        session_factory,
        fact_id="fact-t025-newer",
        character_id=character_id,
        subject_name="Мира",
        fact_key="hobby",
        content="Мира любит ночные прогулки у моря",
        importance=0.8,
        subject_type=MemorySubjectType.CHARACTER,
        source_message_id=None,
        created_at=newer,
        updated_at=newer,
        last_seen_at=newer,
    )

    list_response = await client.get(_memory_facts_url(character_id, limit=50))
    assert list_response.status_code == 200
    payload = list_response.json()
    assert set(payload.keys()) == {"items"}
    assert isinstance(payload["items"], list)
    assert len(payload["items"]) == 2

    # Newest-first ordering by updated/last-seen time.
    assert [item["id"] for item in payload["items"]] == [
        "fact-t025-newer",
        "fact-t025-older",
    ]

    newer_item = payload["items"][0]
    assert newer_item["subject_type"] == "character"
    assert newer_item["subject_name"] == "Мира"
    assert newer_item["content"] == "Мира любит ночные прогулки у моря"
    assert newer_item["importance"] == 0.8
    assert newer_item["source_message_id"] is None
    assert "created_at" in newer_item
    assert "updated_at" in newer_item
    assert "last_seen_at" in newer_item

    older_item = payload["items"][1]
    assert older_item["subject_type"] == "user"
    assert older_item["subject_name"] == "Алексей"
    assert older_item["content"] == "Пользователь живёт в Калининграде"
    assert older_item["source_message_id"] == "msg-t025-1"

    delete_response = await client.delete(
        _memory_fact_url(character_id, "fact-t025-newer")
    )
    assert delete_response.status_code == 204
    assert delete_response.content == b""

    after_delete_response = await client.get(_memory_facts_url(character_id))
    assert after_delete_response.status_code == 200
    remaining_ids = [item["id"] for item in after_delete_response.json()["items"]]
    assert remaining_ids == ["fact-t025-older"]

    missing_delete_response = await client.delete(
        _memory_fact_url(character_id, "does-not-exist")
    )
    assert missing_delete_response.status_code == 404
    missing_payload = missing_delete_response.json()
    assert missing_payload["error"]["code"] == "memory_fact_not_found"
    assert missing_payload["error"]["message"]


async def test_deleted_memory_fact_is_excluded_from_subsequent_prompt_context(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """T026/US3: deleted fact must not appear in prompt context after deletion."""
    (
        character_id,
        conversation_id,
    ) = await _bootstrap_conversation_for_default_character(
        client,
        session_factory,
    )
    # Prevent background extraction from adding noisy facts during this test.
    _install_generate_chat(
        fake_llm,
        extraction_payload=make_fact_extraction_payload(facts=[]),
        summary_payload=make_conversation_summary_payload(
            summary_text="Краткая сводка."
        ),
    )

    marker = "ЛЮБИТ_ФИОЛЕТОВЫЙ_ЧАЙ_T026"
    await _seed_memory_fact(
        session_factory,
        fact_id="fact-t026-delete-me",
        character_id=character_id,
        subject_name="Алексей",
        fact_key="favorite_drink",
        content=f"Пользователь {marker}",
        importance=0.95,
    )

    fake_llm.chunks = ["Запомнил твой вкус."]
    await _send_message_and_complete_reply(
        client,
        conversation_id=conversation_id,
        content="Напомни, какой напиток я люблю?",
    )
    await wait_for_background_tasks(timeout=2.0)

    assert fake_llm.calls, "Expected LLM stream_chat call for first reply"
    first_prompt_text = _all_prompt_text([fake_llm.calls[-1]])
    assert marker in first_prompt_text

    delete_response = await client.delete(
        _memory_fact_url(character_id, "fact-t026-delete-me")
    )
    assert delete_response.status_code == 204

    list_after_delete = await client.get(_memory_facts_url(character_id))
    assert list_after_delete.status_code == 200
    remaining_ids = [item["id"] for item in list_after_delete.json()["items"]]
    assert "fact-t026-delete-me" not in remaining_ids

    fake_llm.chunks = ["Я помню только то, что осталось в памяти."]
    await _send_message_and_complete_reply(
        client,
        conversation_id=conversation_id,
        content="Что ты помнишь о моих вкусах?",
    )
    await wait_for_background_tasks(timeout=2.0)

    assert len(fake_llm.calls) >= 2
    second_prompt_text = _all_prompt_text([fake_llm.calls[-1]])
    assert marker not in second_prompt_text


async def test_memory_visible_across_chats_of_same_character(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """T025/US3: memory is character-scoped across chats of same character."""
    character_id, conversation_a_id = await _create_character_with_conversation(
        client,
        name="Алиса",
        title="Чат А",
    )
    conv_b_resp = await client.post(
        f"/api/characters/{character_id}/conversations",
        json={"title": "Чат Б"},
    )
    assert conv_b_resp.status_code == 201
    conversation_b_id = str(conv_b_resp.json()["conversation"]["id"])
    assert conversation_b_id != conversation_a_id

    marker = "ЛЮБИТ_МОРОЖЕНОЕ_T025_SAME_CHAR"
    await _seed_memory_fact(
        session_factory,
        fact_id="fact-t025-same-char",
        character_id=character_id,
        subject_name="Пользователь",
        fact_key="favorite_food",
        content=f"Пользователь {marker}",
        importance=0.95,
    )

    # Character-scoped API sees the fact regardless of which chat is used.
    list_response = await client.get(_memory_facts_url(character_id))
    assert list_response.status_code == 200
    items = list_response.json()["items"]
    assert [item["id"] for item in items] == ["fact-t025-same-char"]

    # Prevent background extraction from polluting this prompt assertion.
    _install_generate_chat(
        fake_llm,
        extraction_payload=make_fact_extraction_payload(facts=[]),
        summary_payload=make_conversation_summary_payload(summary_text="Сводка."),
    )
    fake_llm.chunks = ["Помню, что ты любишь мороженое."]

    await _send_message_and_complete_reply(
        client,
        conversation_id=conversation_b_id,
        content="Что ты помнишь о моей еде?",
    )
    await wait_for_background_tasks(timeout=2.0)

    assert fake_llm.calls, "Expected LLM stream_chat call for reply in chat B"
    prompt_text = _all_prompt_text([fake_llm.calls[-1]])
    assert marker in prompt_text
    assert "Память персонажа" in prompt_text


async def test_memory_isolated_across_characters_and_delete_scoped_to_character(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """T025/US3: memory is isolated across characters; delete is character-scoped."""
    char_a_id, conv_a_id = await _create_character_with_conversation(
        client,
        name="Персонаж А",
        title="Чат А",
    )
    char_b_id, conv_b_id = await _create_character_with_conversation(
        client,
        name="Персонаж Б",
        title="Чат Б",
    )
    assert char_a_id != char_b_id

    marker_a = "СЕКРЕТ_ПЕРСОНАЖА_А_T025"
    marker_b = "СЕКРЕТ_ПЕРСОНАЖА_Б_T025"
    await _seed_memory_fact(
        session_factory,
        fact_id="fact-t025-char-a",
        character_id=char_a_id,
        subject_name="Пользователь",
        fact_key="secret_a",
        content=f"У персонажа А запомнено: {marker_a}",
        importance=0.9,
    )
    await _seed_memory_fact(
        session_factory,
        fact_id="fact-t025-char-b",
        character_id=char_b_id,
        subject_name="Пользователь",
        fact_key="secret_b",
        content=f"У персонажа Б запомнено: {marker_b}",
        importance=0.9,
    )

    list_a = await client.get(_memory_facts_url(char_a_id))
    list_b = await client.get(_memory_facts_url(char_b_id))
    assert list_a.status_code == 200
    assert list_b.status_code == 200
    ids_a = [item["id"] for item in list_a.json()["items"]]
    ids_b = [item["id"] for item in list_b.json()["items"]]
    assert ids_a == ["fact-t025-char-a"]
    assert ids_b == ["fact-t025-char-b"]

    # Wrong-character delete must not remove another character's fact.
    wrong_delete = await client.delete(_memory_fact_url(char_b_id, "fact-t025-char-a"))
    assert wrong_delete.status_code == 404
    wrong_payload = wrong_delete.json()
    assert wrong_payload["error"]["code"] == "memory_fact_not_found"

    list_a_after_wrong_delete = await client.get(_memory_facts_url(char_a_id))
    assert list_a_after_wrong_delete.status_code == 200
    assert [item["id"] for item in list_a_after_wrong_delete.json()["items"]] == [
        "fact-t025-char-a"
    ]

    # Prompt for character B must not leak character A memory.
    _install_generate_chat(
        fake_llm,
        extraction_payload=make_fact_extraction_payload(facts=[]),
        summary_payload=make_conversation_summary_payload(summary_text="Сводка Б."),
    )
    fake_llm.chunks = ["Отвечаю только из контекста персонажа Б."]
    await _send_message_and_complete_reply(
        client,
        conversation_id=conv_b_id,
        content="Что ты помнишь?",
    )
    await wait_for_background_tasks(timeout=2.0)

    assert fake_llm.calls, "Expected LLM stream_chat call for character B"
    prompt_b = _all_prompt_text([fake_llm.calls[-1]])
    assert marker_b in prompt_b
    assert marker_a not in prompt_b

    # Delete by owning character works.
    delete_a = await client.delete(_memory_fact_url(char_a_id, "fact-t025-char-a"))
    assert delete_a.status_code == 204
    list_a_after_delete = await client.get(_memory_facts_url(char_a_id))
    assert list_a_after_delete.status_code == 200
    assert list_a_after_delete.json()["items"] == []

    # Character B data remains intact.
    list_b_after = await client.get(_memory_facts_url(char_b_id))
    assert list_b_after.status_code == 200
    assert [item["id"] for item in list_b_after.json()["items"]] == ["fact-t025-char-b"]
