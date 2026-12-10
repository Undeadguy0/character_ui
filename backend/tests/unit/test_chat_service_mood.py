"""Unit test: chat mood pipeline call order (US1 / T029, DECISIONS #4).

Asserts: user message persisted → decay → evaluate → prompt build → LLM call.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Mapping, Sequence
from typing import Any

# Register ORM tables on Base.metadata before db_engine create_all.
import app.models.character  # noqa: F401
import app.models.emotion_log  # noqa: F401
import app.models.message  # noqa: F401
import app.models.mood  # noqa: F401
import pytest
from app.emotions.types import EmotionAxis
from app.evaluator.base import EvaluationInput, EvaluationResult
from app.evaluator.fallback import SafeEvaluationOutcome
from app.models.message import Message as MessageModel
from app.models.message import MessageRole
from app.services.chat_service import ChatService
from app.services.memory_service import MemoryContext, MemoryService
from app.services.mood_service import MoodService
from app.services.prompt_builder import (
    build_reply_messages as real_build_reply_messages,
)
from sqlalchemy.ext.asyncio import AsyncSession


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
    steps: list[str] = []
    user_message_id: dict[str, str] = {}

    def recording_build_reply_messages(
        *args: Any, **kwargs: Any
    ) -> list[dict[str, str]]:
        steps.append("prompt")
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

    user_message = await service.create_user_message("Мне сегодня радостно!")
    user_message_id["id"] = user_message.id
    steps.append("persist")

    reply = await service.generate_reply(user_message.id)

    assert reply.status == "completed"
    assert reply.content == "Ок, поняла."
    assert safe_evaluator.calls
    assert len(llm.calls) == 1
    assert steps == ["persist", "decay", "evaluate", "prompt", "llm"]
