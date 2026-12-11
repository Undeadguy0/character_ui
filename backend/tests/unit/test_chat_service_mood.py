"""Unit test: chat mood pipeline call order (US1 / T029, 008 / T024).

Asserts: user message persisted → decay → evaluate → prompt build → LLM call.
Also verifies explicit character/conversation context is passed through the
chat service (no default constants) and that prompt builder receives persona
and character meta context.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Mapping, Sequence
from typing import Any

# Register ORM tables on Base.metadata before db_engine create_all.
import app.models.character  # noqa: F401
import app.models.character_friend  # noqa: F401
import app.models.conversation  # noqa: F401
import app.models.emotion_log  # noqa: F401
import app.models.memory  # noqa: F401
import app.models.message  # noqa: F401
import app.models.mood  # noqa: F401
import pytest
from app.emotions.types import EmotionAxis
from app.evaluator.base import EvaluationInput, EvaluationResult
from app.evaluator.fallback import SafeEvaluationOutcome
from app.models.character import CharacterProfile
from app.models.character_friend import CharacterFriend
from app.models.conversation import Conversation
from app.models.message import Message as MessageModel
from app.models.message import MessageRole
from app.services.chat_service import CharacterPromptContext, ChatService
from app.services.memory_service import MemoryContext, MemoryService
from app.services.mood_service import MoodService
from app.services.prompt_builder import (
    build_reply_messages as real_build_reply_messages,
)
from sqlalchemy.ext.asyncio import AsyncSession


def make_character_profile(
    *,
    character_id: str = "char-mood",
    name: str = "Мира",
    system_prompt: str = "",
) -> CharacterProfile:
    """Create a minimal valid character profile for unit tests."""
    return CharacterProfile(
        id=character_id,
        name=name,
        system_prompt=system_prompt,
        backstory="Любит наблюдать за людьми.",
        lore="Живёт у моря.",
        city="Калининград",
        country="Россия",
        baseline_joy=0.5,
        baseline_anger=0.1,
        baseline_sadness=0.1,
        baseline_fear=0.1,
        baseline_interest=0.5,
        baseline_trust=0.5,
        sensitivity_joy=1.0,
        sensitivity_anger=1.0,
        sensitivity_sadness=1.0,
        sensitivity_fear=1.0,
        sensitivity_interest=1.0,
        sensitivity_trust=1.0,
        decay_half_life_joy_hours=24.0,
        decay_half_life_anger_hours=24.0,
        decay_half_life_sadness_hours=24.0,
        decay_half_life_fear_hours=24.0,
        decay_half_life_interest_hours=24.0,
        decay_half_life_trust_hours=24.0,
    )


async def seed_character_context(
    db_session: AsyncSession,
    *,
    character_id: str = "char-mood",
    conversation_id: str = "conv-mood",
    name: str = "Мира",
    system_prompt: str = "",
) -> tuple[CharacterProfile, Conversation]:
    """Persist character + conversation + one friend for explicit-context tests."""
    profile = make_character_profile(
        character_id=character_id,
        name=name,
        system_prompt=system_prompt,
    )
    conversation = Conversation(
        id=conversation_id,
        character_id=character_id,
        title="Чат настроения",
    )
    db_session.add(profile)
    db_session.add(conversation)
    db_session.add(
        CharacterFriend(
            character_id=character_id,
            name="Алексей",
            relationship="друг",
            notes="любит чай",
        )
    )
    await db_session.commit()
    await db_session.refresh(profile)
    await db_session.refresh(conversation)
    return profile, conversation


class RecordingLLMClient:
    """Fake LLM that records ``llm`` on the shared steps list before yielding."""

    def __init__(self, steps: list[str], chunks: Sequence[str] | None = None) -> None:
        self._steps = steps
        self.chunks: list[str] = (
            list(chunks) if chunks is not None else ["Ок, ", "поняла."]
        )
        self.calls: list[list[Mapping[str, Any]]] = []

    async def stream_chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> AsyncIterator[str]:
        del model
        self._steps.append("llm")
        self.calls.append([dict(item) for item in messages])
        for chunk in self.chunks:
            yield chunk


class RecordingSafeEvaluator:
    """Fake SafeEmotionEvaluator that records ``evaluate`` and checks DB persist."""

    def __init__(
        self,
        steps: list[str],
        *,
        session: AsyncSession,
        user_message_id: dict[str, str],
    ) -> None:
        self._steps = steps
        self._session = session
        self._user_message_id = user_message_id
        self.calls: list[EvaluationInput] = []

    async def evaluate(self, input: EvaluationInput) -> SafeEvaluationOutcome:
        message_id = self._user_message_id.get("id")
        assert message_id, "user message id must be set before evaluate"
        row = await self._session.get(MessageModel, message_id)
        assert row is not None, "user message must exist in DB before evaluate"
        assert row.role == MessageRole.USER
        assert row.content == input.text

        self._steps.append("evaluate")
        self.calls.append(input)
        return SafeEvaluationOutcome(
            result=EvaluationResult(
                deltas={EmotionAxis.JOY: 0.5},
                confidence=0.9,
                raw=None,
                provider="recording-fake",
            ),
            failed=False,
            reason_code=None,
        )


class RecordingMoodService(MoodService):
    """MoodService that records ``decay`` when ``apply_decay`` runs."""

    def __init__(self, *, session: AsyncSession, steps: list[str]) -> None:
        super().__init__(session=session)
        self._steps = steps

    async def apply_decay(self, state, profile, now):  # type: ignore[no-untyped-def]
        self._steps.append("decay")
        return await super().apply_decay(state, profile, now)


class NoOpMemoryService(MemoryService):
    """No-op memory service to keep this test focused on reply pipeline order."""

    def __init__(self) -> None:
        super().__init__(llm_client=None)

    async def load_memory_context(self, *args: Any, **kwargs: Any) -> MemoryContext:
        del args, kwargs
        return MemoryContext(facts=[], summary_text=None)

    async def process_completed_exchange(self, *args: Any, **kwargs: Any) -> None:
        del args, kwargs
        return None


async def test_reply_pipeline_order_persist_decay_evaluate_prompt_llm(
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DECISIONS #4: persist → decay/evaluate → prompt → LLM (FR-010)."""
    await seed_character_context(
        db_session,
        character_id="char-mood",
        conversation_id="conv-mood",
        name="Мира",
        system_prompt="",
    )

    steps: list[str] = []
    user_message_id: dict[str, str] = {}
    prompt_kwargs: dict[str, Any] = {}

    def recording_build_reply_messages(
        *args: Any, **kwargs: Any
    ) -> list[dict[str, str]]:
        steps.append("prompt")
        prompt_kwargs.update(kwargs)
        return real_build_reply_messages(*args, **kwargs)

    monkeypatch.setattr(
        "app.services.chat_service.build_reply_messages",
        recording_build_reply_messages,
    )

    llm = RecordingLLMClient(steps)
    mood_service = RecordingMoodService(session=db_session, steps=steps)
    safe_evaluator = RecordingSafeEvaluator(
        steps,
        session=db_session,
        user_message_id=user_message_id,
    )
    service = ChatService(
        session=db_session,
        llm_client=llm,
        mood_service=mood_service,
        safe_evaluator=safe_evaluator,
        memory_service=NoOpMemoryService(),
    )

    user_message = await service.create_user_message(
        "Мне сегодня радостно!",
        character_id="char-mood",
        conversation_id="conv-mood",
    )
    user_message_id["id"] = user_message.id
    steps.append("persist")

    reply = await service.generate_reply(
        user_message.id,
        character_id="char-mood",
        conversation_id="conv-mood",
    )

    assert reply.status == "completed"
    assert reply.content == "Ок, поняла."
    assert safe_evaluator.calls
    assert len(llm.calls) == 1
    assert steps == ["persist", "decay", "evaluate", "prompt", "llm"]

    # Explicit context is passed to prompt builder (no default persona constant).
    assert prompt_kwargs["persona"] == ""
    character = prompt_kwargs["character"]
    assert isinstance(character, CharacterPromptContext)
    assert character.name == "Мира"
    assert character.city == "Калининград"
    assert [friend["name"] for friend in character.friends] == ["Алексей"]

    prompt_messages = llm.calls[0]
    system_messages = [
        str(message["content"])
        for message in prompt_messages
        if message.get("role") == "system"
    ]
    # Prompt block 1 is seed fallback when system_prompt is empty.
    from app.llm.prompts import load_character_system_prompt

    assert system_messages[0] == load_character_system_prompt()
    # Prompt block 2 carries explicit character meta.
    assert "Имя: Мира" in system_messages[1]
    assert "Калининград" in system_messages[1]
    assert "Алексей" in system_messages[1]
