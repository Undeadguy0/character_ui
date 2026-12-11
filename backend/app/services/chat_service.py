"""Chat orchestration: persist user messages, stream LLM replies, list history."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.evaluator.base import EvaluationInput
from app.evaluator.fallback import EvaluatorFailureReason, SafeEmotionEvaluator

# (no stub prompt fallback: explicit character context is required)
from app.models.character import CharacterProfile
from app.models.character_friend import CharacterFriend
from app.models.conversation import Conversation
from app.models.message import (
    Message as MessageModel,
)
from app.models.message import (
    MessageRole,
    MessageStatus,
    MessageType,
)
from app.schemas.chat import ErrorObject
from app.schemas.chat import Message as MessageDTO
from app.services.character_service import CharacterNotFoundError
from app.services.conversation_service import (
    ConversationNotFoundError,
    ConversationOwnershipError,
)
from app.services.memory_service import MemoryContext, MemoryService
from app.services.mood_service import MoodService, mood_vector_from_state
from app.services.prompt_builder import build_reply_messages
from app.utils import sse

logger = logging.getLogger(__name__)

REPLY_GENERATION_FAILED_CODE = "reply_generation_failed"
REPLY_GENERATION_FAILED_MESSAGE = "Не удалось получить ответ. Попробуйте ещё раз."
ASSESSMENT_UNAVAILABLE_MESSAGE = "Эмоциональная оценка недоступна."
STORY_GAP_TIMEOUT_SECONDS = 10.0
STORY_PROMPT_TIMELINE_LIMIT = 5
NEWS_PROMPT_LIMIT = 5


@dataclass(slots=True, frozen=True)
class CharacterPromptContext:
    """Prompt-only character context (avoids async lazy relationship access)."""

    name: str
    system_prompt: str
    backstory: str | None
    lore: str | None
    city: str | None
    country: str | None
    friends: list[dict[str, str | None]]


class ChatServiceError(Exception):
    """Base error with a stable code and user-safe message."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class MessageNotFoundError(ChatServiceError):
    """Raised when the target user message does not exist."""

    def __init__(self, user_message_id: str) -> None:
        super().__init__(
            code="message_not_found",
            message="Сообщение не найдено.",
        )
        self.user_message_id = user_message_id


class ReplyConflictError(ChatServiceError):
    """Raised when a reply is already in flight or not retryable."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(code=code, message=message)


class SupportsStreamChat(Protocol):
    """Minimal LLM client surface used by ChatService."""

    def stream_chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> AsyncIterator[str]: ...


class ChatService:
    """Persist-before-generate chat flow for an explicit conversation context."""

    # Process-wide set of user message ids with an active stream attempt.
    _in_flight_message_ids: set[str] = set()

    def __init__(
        self,
        *,
        session: AsyncSession,
        llm_client: SupportsStreamChat,
        mood_service: MoodService | None = None,
        safe_evaluator: SafeEmotionEvaluator | None = None,
        memory_service: MemoryService | None = None,
        story_service: Any | None = None,
        news_service: Any | None = None,
        style_service: Any | None = None,
    ) -> None:
        self._session = session
        self._llm_client = llm_client
        self._mood_service = mood_service
        self._safe_evaluator = safe_evaluator
        self._memory_service = memory_service or MemoryService(
            llm_client=llm_client,  # type: ignore[arg-type]
        )
        self._story_service = story_service
        self._news_service = news_service
        self._style_service = style_service
        # Set during reply streaming when the safe evaluator reports failure (US4).
        self.assessment_unavailable: bool = False
        self.assessment_unavailable_reason: EvaluatorFailureReason | None = None

    async def create_user_message(
        self,
        content: str,
        *,
        character_id: str,
        conversation_id: str,
    ) -> MessageDTO:
        """Store a completed user message before reply generation starts."""
        normalized = content.strip()
        if not normalized:
            raise ValueError("Message content must not be empty or whitespace-only")

        conversation = await self._resolve_conversation(character_id, conversation_id)
        message = MessageModel(
            role=MessageRole.USER,
            content=normalized,
            status=MessageStatus.COMPLETED,
            conversation_id=conversation.id,
        )
        self._session.add(message)
        conversation.updated_at = datetime.now(UTC)
        await self._session.commit()
        await self._session.refresh(message)
        return self._to_dto(message)

    async def generate_reply(
        self,
        user_message_id: str,
        *,
        character_id: str,
        conversation_id: str,
    ) -> MessageDTO:
        """Create a pending character reply, stream the LLM, persist completed."""
        async for _event in self.stream_reply(
            user_message_id,
            character_id=character_id,
            conversation_id=conversation_id,
        ):
            pass
        reply = await self._latest_reply_for(user_message_id, conversation_id)
        if reply is None:
            msg = f"No character reply found for user message {user_message_id!r}"
            raise RuntimeError(msg)
        return self._to_dto(reply)

    async def start_reply_stream(
        self,
        user_message_id: str,
        *,
        character_id: str,
        conversation_id: str,
    ) -> AsyncIterator[str]:
        """Acquire a reply attempt and return the SSE event iterator.

        Raises before any event is produced so HTTP handlers can map 404/409.
        """
        character = await self._load_character_context(character_id)
        conversation = await self._resolve_conversation(character_id, conversation_id)
        user_message, reply = await self._acquire_reply_attempt(
            user_message_id,
            conversation_id=conversation.id,
        )
        return self._stream_reply_events(
            user_message,
            reply,
            character_id=character_id,
            conversation=conversation,
            character=character,
        )

    async def stream_reply(
        self,
        user_message_id: str,
        *,
        character_id: str,
        conversation_id: str,
    ) -> AsyncIterator[str]:
        """Yield SSE events while generating a character reply."""
        events = await self.start_reply_stream(
            user_message_id,
            character_id=character_id,
            conversation_id=conversation_id,
        )
        async for event in events:
            yield event

    async def retry_reply(
        self,
        user_message_id: str,
        *,
        character_id: str,
        conversation_id: str,
    ) -> MessageDTO:
        """Reset a failed reply attempt for the same user message (failed→pending)."""
        conversation = await self._resolve_conversation(character_id, conversation_id)
        await self._get_user_message_in_conversation(user_message_id, conversation.id)
        if user_message_id in ChatService._in_flight_message_ids:
            raise ReplyConflictError(
                code="reply_in_progress",
                message="Ответ уже генерируется. Дождитесь завершения.",
            )

        latest = await self._latest_reply_for(user_message_id, conversation.id)
        if latest is None or latest.status != MessageStatus.FAILED:
            raise ReplyConflictError(
                code="reply_not_retryable",
                message="Повтор доступен только для неудавшегося ответа.",
            )

        self._reset_reply_attempt(latest)
        conversation.updated_at = datetime.now(UTC)
        await self._session.commit()
        await self._session.refresh(latest)
        return self._to_dto(latest)

    async def list_messages(
        self,
        *,
        character_id: str,
        conversation_id: str,
    ) -> list[MessageDTO]:
        """Return conversation messages in chronological order."""
        conversation = await self._resolve_conversation(character_id, conversation_id)
        rows = await self._load_messages(conversation.id)
        return [self._to_dto(row) for row in rows]

    async def create_news_card_message(
        self,
        *,
        character_id: str,
        conversation_id: str,
        source_name: str,
        original_url: str,
        title: str | None = None,
        summary: str | None = None,
        content: str = "",
        is_fiction: bool = False,
    ) -> MessageDTO:
        """Persist a real-news chat timeline card.

        News cards are distinct timeline items (type=news_card) with a real source.
        Fictional stories must never be represented as news_card.
        """
        if is_fiction:
            raise ValueError("Fictional story cannot be represented as news_card")

        normalized_source = source_name.strip()
        normalized_url = original_url.strip()
        if not normalized_source or not normalized_url:
            raise ValueError("News card requires source_name and original_url")

        normalized_title = title.strip() if isinstance(title, str) else title
        normalized_summary = summary.strip() if isinstance(summary, str) else summary
        if normalized_title == "":
            normalized_title = None
        if normalized_summary == "":
            normalized_summary = None

        conversation = await self._resolve_conversation(character_id, conversation_id)
        message = MessageModel(
            role=MessageRole.CHARACTER,
            content=content.strip() if isinstance(content, str) else "",
            status=MessageStatus.COMPLETED,
            message_type=MessageType.NEWS_CARD,
            conversation_id=conversation.id,
            source_name=normalized_source,
            original_url=normalized_url,
            title=normalized_title,
            summary=normalized_summary,
            is_fiction=False,
        )
        self._session.add(message)
        conversation.updated_at = datetime.now(UTC)
        await self._session.commit()
        await self._session.refresh(message)
        return self._to_dto(message)

    async def _acquire_reply_attempt(
        self,
        user_message_id: str,
        *,
        conversation_id: str,
    ) -> tuple[MessageModel, MessageModel]:
        """Mark generation in-flight and return (user_message, pending reply)."""
        user_message = await self._get_user_message_in_conversation(
            user_message_id,
            conversation_id,
        )
        if user_message_id in ChatService._in_flight_message_ids:
            raise ReplyConflictError(
                code="reply_in_progress",
                message="Ответ уже генерируется. Дождитесь завершения.",
            )

        ChatService._in_flight_message_ids.add(user_message_id)
        try:
            latest = await self._latest_reply_for(user_message_id, conversation_id)
            if latest is not None and latest.status in (
                MessageStatus.PENDING,
                MessageStatus.FAILED,
            ):
                self._reset_reply_attempt(latest)
                reply = latest
            else:
                reply = MessageModel(
                    role=MessageRole.CHARACTER,
                    content="",
                    status=MessageStatus.PENDING,
                    reply_to_message_id=user_message.id,
                    conversation_id=user_message.conversation_id,
                )
                self._session.add(reply)

            await self._session.commit()
            await self._session.refresh(reply)
            return user_message, reply
        except Exception:
            ChatService._in_flight_message_ids.discard(user_message_id)
            raise

    async def _stream_reply_events(
        self,
        user_message: MessageModel,
        reply: MessageModel,
        *,
        character_id: str,
        conversation: Conversation,
        character: CharacterPromptContext,
    ) -> AsyncIterator[str]:
        """Stream SSE events for an acquired pending reply attempt."""
        self.assessment_unavailable = False
        self.assessment_unavailable_reason = None
        try:
            # Decay / evaluate / persist mood before prompt assembly (FR-010).
            prompt_messages = await self._prepare_reply_prompt(
                user_message,
                character_id=character_id,
                conversation=conversation,
                character=character,
            )
            # Story-step failures are handled fail-safe but may roll back the
            # shared session; refresh the pending reply before streaming/persist.
            try:
                await self._session.refresh(reply)
            except Exception:
                logger.exception(
                    "Failed to refresh pending reply after prompt preparation"
                )

            yield sse.reply_started(
                message_id=user_message.id,
                reply_message_id=reply.id,
            )

            if self.assessment_unavailable:
                reason = self.assessment_unavailable_reason
                yield sse.evaluation_unavailable(
                    message=ASSESSMENT_UNAVAILABLE_MESSAGE,
                    reason_code=str(reason) if reason is not None else None,
                )

            parts: list[str] = []
            try:
                async for delta in self._llm_client.stream_chat(prompt_messages):
                    parts.append(delta)
                    yield sse.reply_chunk(
                        message_id=user_message.id,
                        reply_message_id=reply.id,
                        delta=delta,
                    )
            except Exception:
                await self._mark_reply_failed(reply)
                yield sse.reply_failed(
                    message_id=user_message.id,
                    reply_message_id=reply.id,
                    error_code=REPLY_GENERATION_FAILED_CODE,
                    error_message=REPLY_GENERATION_FAILED_MESSAGE,
                )
                return

            content = "".join(parts)
            reply.content = content
            reply.status = MessageStatus.COMPLETED
            reply.error_code = None
            reply.error_message = None
            conversation.updated_at = datetime.now(UTC)
            await self._session.commit()
            await self._session.refresh(reply)

            # Post-reply memory processing runs in background and must never
            # delay or break the visible reply path.
            known_friends = [
                name for friend in character.friends if (name := friend.get("name"))
            ]
            self._schedule_memory_processing(
                character_id=character_id,
                conversation_id=user_message.conversation_id,
                user_message_id=user_message.id,
                user_message=user_message.content,
                character_reply=content,
                character_name=character.name,
                known_friends=known_friends,
            )

            yield sse.reply_completed(
                message_id=user_message.id,
                reply_message_id=reply.id,
                content=content,
            )
        finally:
            ChatService._in_flight_message_ids.discard(user_message.id)

    def _get_story_service(self) -> Any | None:
        """Return injected StoryService or lazily construct one when deps allow.

        Construction is local to chat_service to keep story integration optional
        and avoid import-time coupling in callers that do not use stories.
        """
        if self._story_service is not None:
            return self._story_service

        if self._mood_service is None or self._safe_evaluator is None:
            return None

        from app.services.story_service import StoryService

        return StoryService(
            session=self._session,
            llm_client=self._llm_client,  # type: ignore[arg-type]
            mood_service=self._mood_service,
            safe_evaluator=self._safe_evaluator,
        )

    async def _run_story_gap_generation_safe(
        self,
        *,
        user_message: MessageModel,
        character_id: str,
    ) -> dict[str, Any] | list[object]:
        """Run story-gap generation fail-safe and return prompt timeline context.

        The story step must never block chat reply generation (FR-014). Any
        generation/check/evaluation/timeout failure is logged and collapsed to an
        empty timeline context for this prompt.

        Story evaluator/generation failures are contained here and must not set
        user-message assessment-unavailable warning state.
        """
        story_service = self._get_story_service()
        if story_service is None:
            return []

        conversation_id = user_message.conversation_id
        user_message_id = user_message.id
        now = datetime.now(UTC)
        try:
            await asyncio.wait_for(
                story_service.generate_for_gap(
                    character_id=character_id,
                    conversation_id=conversation_id,
                    now=now,
                    exclude_message_id=user_message_id,
                ),
                timeout=STORY_GAP_TIMEOUT_SECONDS,
            )
        except TimeoutError:
            logger.warning(
                "Story gap generation timed out; continuing without new stories "
                "(conversation_id=%s, user_message_id=%s)",
                conversation_id,
                user_message_id,
            )
            await self._rollback_after_story_step_failure(user_message)
        except Exception:
            logger.exception(
                "Story gap generation failed; continuing without new stories "
                "(conversation_id=%s, user_message_id=%s)",
                conversation_id,
                user_message_id,
            )
            await self._rollback_after_story_step_failure(user_message)

        try:
            story_context: dict[
                str, Any
            ] = await story_service.get_prompt_timeline_context(
                character_id=character_id,
                conversation_id=conversation_id,
                limit=STORY_PROMPT_TIMELINE_LIMIT,
                now=now,
            )
            return story_context
        except Exception:
            logger.exception(
                "Story timeline load failed; continuing without story context "
                "(conversation_id=%s, user_message_id=%s)",
                conversation_id,
                user_message_id,
            )
            await self._rollback_after_story_step_failure(user_message)
            return []

    async def _rollback_after_story_step_failure(
        self,
        user_message: MessageModel,
    ) -> None:
        """Rollback a dirty session after story-step failure and keep ORM usable.

        The shared async session may contain a failed transaction or expired
        objects after a story error. Rollback keeps the failure non-fatal, and
        refreshing the user message prevents MissingGreenlet on later access.
        """
        try:
            await self._session.rollback()
        except Exception:
            logger.exception("Story step rollback failed")
            return
        try:
            await self._session.refresh(user_message)
        except Exception:
            logger.exception("Failed to refresh user message after story rollback")

    def _get_news_service(self) -> Any | None:
        """Return injected NewsService or lazily construct one from the session.

        Construction is local to keep news integration optional and to avoid
        import-time coupling in callers that do not use news.
        """
        if self._news_service is not None:
            return self._news_service

        try:
            from app.services.news_service import NewsService

            return NewsService(session=self._session)
        except Exception:
            logger.exception("Failed to construct NewsService; continuing without news")
            return None

    async def _load_news_context_safe(
        self,
        *,
        user_message: MessageModel,
        character_id: str,
    ) -> list[dict[str, object]]:
        """Load cached news for prompt context; never raise into the chat path.

        RSS/news read failures must not block message persistence or reply
        generation (feature 005 / T015). On any failure this returns an empty
        list so the prompt builder falls back to the empty news slot.
        """
        news_service = self._get_news_service()
        if news_service is None:
            return []

        try:
            rows = await news_service.list_news(
                character_id=character_id,
                limit=NEWS_PROMPT_LIMIT,
            )
        except Exception:
            logger.exception(
                "News context load failed; continuing without news "
                "(conversation_id=%s, user_message_id=%s)",
                user_message.conversation_id,
                user_message.id,
            )
            await self._rollback_after_news_step_failure(user_message)
            return []

        items: list[dict[str, object]] = []
        for item, source in rows:
            items.append(
                {
                    "source_name": source.name if source is not None else "",
                    "title": item.title,
                    "summary": item.summary,
                    "original_url": item.original_url,
                    "published_at": item.published_at,
                }
            )
        return items

    async def _rollback_after_news_step_failure(
        self,
        user_message: MessageModel,
    ) -> None:
        """Rollback a dirty session after news-read failure and keep ORM usable.

        A failed DB read can leave the shared async session in an aborted
        transaction state. Rollback keeps the failure non-fatal; refreshing the
        user message prevents stale/expired-object issues on later access.
        """
        try:
            await self._session.rollback()
        except Exception:
            logger.exception("News step rollback failed")
            return
        try:
            await self._session.refresh(user_message)
        except Exception:
            logger.exception("Failed to refresh user message after news rollback")

    def _get_style_service(self) -> Any | None:
        """Return injected StyleService or lazily construct one from the session.

        Construction is local to keep style integration optional and to avoid
        import-time coupling in callers that do not use style adaptation.
        """
        if self._style_service is not None:
            return self._style_service

        try:
            from app.services.style_service import StyleService

            return StyleService(session=self._session)
        except Exception:
            logger.exception(
                "Failed to construct StyleService; continuing without style profile"
            )
            return None

    async def _load_style_context_safe(
        self,
        *,
        user_message: MessageModel,
        character_id: str,
    ) -> object | None:
        """Load style profile for prompt context; never raise into the chat path.

        Style profile load/create failures must not block message persistence or
        reply generation (feature 005 / T022). On any failure this returns None
        so the prompt builder uses default style values.
        """
        style_service = self._get_style_service()
        if style_service is None:
            return None

        try:
            profile: object | None = await style_service.get_or_create_profile(
                character_id
            )
            return profile
        except Exception:
            logger.exception(
                "Style context load failed; continuing with default style "
                "(conversation_id=%s, user_message_id=%s)",
                user_message.conversation_id,
                user_message.id,
            )
            await self._rollback_after_style_step_failure(user_message)
            return None

    async def _rollback_after_style_step_failure(
        self,
        user_message: MessageModel,
    ) -> None:
        """Rollback a dirty session after style-read failure and keep ORM usable.

        A failed DB read/create can leave the shared async session in an aborted
        transaction state. Rollback keeps the failure non-fatal; refreshing the
        user message prevents stale/expired-object issues on later access.
        """
        try:
            await self._session.rollback()
        except Exception:
            logger.exception("Style step rollback failed")
            return
        try:
            await self._session.refresh(user_message)
        except Exception:
            logger.exception("Failed to refresh user message after style rollback")

    async def _prepare_reply_prompt(
        self,
        user_message: MessageModel,
        *,
        character_id: str,
        conversation: Conversation,
        character: CharacterPromptContext,
    ) -> list[dict[str, str]]:
        """Apply mood updates (when wired) and build the LLM prompt messages."""
        history = await self._history_for_prompt(
            user_message_id=user_message.id,
            conversation_id=conversation.id,
        )
        # Feature 004: fail-safe story-gap generation before prompt assembly.
        # Any failure/timeout is contained inside the helper; chat continues.
        story_context = await self._run_story_gap_generation_safe(
            user_message=user_message,
            character_id=character_id,
        )
        # Feature 005: fail-safe cached-news load before prompt assembly.
        # RSS/news read failures must never block reply generation.
        news_context = await self._load_news_context_safe(
            user_message=user_message,
            character_id=character_id,
        )
        # Feature 005: fail-safe style profile load before prompt assembly.
        # Style load/create failures must never block reply generation.
        style_context = await self._load_style_context_safe(
            user_message=user_message,
            character_id=character_id,
        )

        mood_service = self._mood_service
        safe_evaluator = self._safe_evaluator
        if mood_service is None or safe_evaluator is None:
            memory_context = await self._load_memory_context_safe(
                user_message,
                character_id=character_id,
            )
            return build_reply_messages(
                history=history,
                user_message=user_message.content,
                persona=character.system_prompt,
                mood=None,
                character=character,
                memory_facts=memory_context.facts,
                memory_summary=memory_context.summary_text,
                stories=story_context,
                news=news_context,
                style=style_context,
            )

        now = datetime.now(UTC)
        profile = await self._session.get(CharacterProfile, character_id)
        if profile is None:
            raise CharacterNotFoundError(character_id)

        state = await mood_service.get_or_create_state(character_id, now=now)
        state = await mood_service.apply_decay(state, profile, now)
        mood_vector = mood_vector_from_state(state)

        already_applied = await mood_service.has_applied_evaluation(user_message.id)
        if not already_applied:
            outcome = await safe_evaluator.evaluate(
                EvaluationInput(
                    text=user_message.content,
                    source="user_message",
                    context=[item["content"] for item in history],
                    mood_snapshot=mood_vector,
                )
            )
            if outcome.failed:
                self.assessment_unavailable = True
                self.assessment_unavailable_reason = outcome.reason_code
            else:
                apply_result = await mood_service.record_evaluation(
                    state=state,
                    profile=profile,
                    evaluation=outcome.result,
                    message_id=user_message.id,
                    reason=user_message.content,
                    now=now,
                )
                mood_vector = apply_result.mood

        memory_context = await self._load_memory_context_safe(
            user_message,
            character_id=character_id,
        )

        return build_reply_messages(
            history=history,
            user_message=user_message.content,
            persona=character.system_prompt,
            mood=mood_vector,
            character=character,
            memory_facts=memory_context.facts,
            memory_summary=memory_context.summary_text,
            stories=story_context,
            news=news_context,
            style=style_context,
        )

    async def _load_memory_context_safe(
        self,
        user_message: MessageModel,
        *,
        character_id: str,
    ) -> MemoryContext:
        """Load relevant memory context; never raise into the chat path."""
        try:
            return await self._memory_service.load_memory_context(
                self._session,
                character_id=character_id,
                current_message=user_message.content,
            )
        except Exception:
            logger.exception("Memory context load failed; continuing without memory")
            return MemoryContext(facts=[], summary_text=None)

    def _schedule_memory_processing(
        self,
        *,
        character_id: str,
        conversation_id: str,
        user_message_id: str,
        user_message: str,
        character_reply: str,
        character_name: str,
        known_friends: list[str],
    ) -> None:
        """Schedule post-reply memory extraction/summary without blocking reply."""
        try:
            task = asyncio.create_task(
                self._run_memory_processing_task(
                    character_id=character_id,
                    conversation_id=conversation_id,
                    user_message_id=user_message_id,
                    user_message=user_message,
                    character_reply=character_reply,
                    character_name=character_name,
                    known_friends=known_friends,
                )
            )
            task.add_done_callback(self._consume_memory_task_result)
        except Exception:
            logger.exception("Failed to schedule memory processing task")

    @staticmethod
    def _consume_memory_task_result(task: asyncio.Task[None]) -> None:
        """Consume background task exceptions to avoid unhandled task warnings."""
        try:
            task.result()
        except asyncio.CancelledError:
            return
        except Exception:
            logger.exception("Memory processing background task failed")

    async def _run_memory_processing_task(
        self,
        *,
        character_id: str,
        conversation_id: str,
        user_message_id: str,
        user_message: str,
        character_reply: str,
        character_name: str,
        known_friends: list[str],
    ) -> None:
        """Run memory extraction/summary in a fresh session (background)."""
        try:
            bind = self._session.bind
            if bind is None:
                logger.error("Memory processing skipped: request session has no bind")
                return

            session_factory = async_sessionmaker(
                bind=bind,
                class_=AsyncSession,
                expire_on_commit=False,
            )
            async with session_factory() as session:
                try:
                    await self._memory_service.process_completed_exchange(
                        session,
                        character_id=character_id,
                        conversation_id=conversation_id,
                        user_message_id=user_message_id,
                        user_message=user_message,
                        character_reply=character_reply,
                        character_name=character_name,
                        known_friends=known_friends,
                    )
                except Exception:
                    logger.exception(
                        "Memory processing failed inside background task session"
                    )
                    try:
                        await session.rollback()
                    except Exception:
                        logger.exception(
                            "Memory processing rollback failed in background task"
                        )
        except Exception:
            logger.exception("Memory processing background task could not run")

    async def _mark_reply_failed(self, reply: MessageModel) -> None:
        """Persist failed status; discard any partial buffered content."""
        reply.content = ""
        reply.status = MessageStatus.FAILED
        reply.error_code = REPLY_GENERATION_FAILED_CODE
        reply.error_message = REPLY_GENERATION_FAILED_MESSAGE
        await self._session.commit()
        await self._session.refresh(reply)

    @staticmethod
    def _reset_reply_attempt(reply: MessageModel) -> None:
        """Clear content/errors and mark the reply row as a fresh pending attempt."""
        reply.content = ""
        reply.status = MessageStatus.PENDING
        reply.error_code = None
        reply.error_message = None

    async def _resolve_conversation(
        self,
        character_id: str,
        conversation_id: str,
    ) -> Conversation:
        """Return conversation after validating ownership."""
        conversation = await self._session.get(Conversation, conversation_id)
        if conversation is None:
            raise ConversationNotFoundError(conversation_id)
        if conversation.character_id != character_id:
            raise ConversationOwnershipError(
                conversation_id=conversation_id,
                character_id=character_id,
            )
        return conversation

    async def _load_character_context(
        self,
        character_id: str,
    ) -> CharacterPromptContext:
        """Load character profile + friends for prompt/meta/memory attribution."""
        profile = await self._session.get(CharacterProfile, character_id)
        if profile is None:
            raise CharacterNotFoundError(character_id)

        stmt = (
            select(CharacterFriend)
            .where(CharacterFriend.character_id == character_id)
            .order_by(CharacterFriend.created_at.asc(), CharacterFriend.id.asc())
        )
        result = await self._session.scalars(stmt)
        friends = [
            {
                "name": friend.name,
                "relationship": friend.relationship,
                "notes": friend.notes,
            }
            for friend in result.all()
        ]
        return CharacterPromptContext(
            name=profile.name,
            system_prompt=profile.system_prompt,
            backstory=profile.backstory,
            lore=profile.lore,
            city=profile.city,
            country=profile.country,
            friends=friends,
        )

    async def _get_user_message(self, user_message_id: str) -> MessageModel:
        message = await self._session.get(MessageModel, user_message_id)
        if message is None or message.role != MessageRole.USER:
            raise MessageNotFoundError(user_message_id)
        return message

    async def _get_user_message_in_conversation(
        self,
        user_message_id: str,
        conversation_id: str,
    ) -> MessageModel:
        message = await self._get_user_message(user_message_id)
        if message.conversation_id != conversation_id:
            raise MessageNotFoundError(user_message_id)
        return message

    async def _latest_reply_for(
        self,
        user_message_id: str,
        conversation_id: str,
    ) -> MessageModel | None:
        stmt = (
            select(MessageModel)
            .where(
                MessageModel.role == MessageRole.CHARACTER,
                MessageModel.reply_to_message_id == user_message_id,
                MessageModel.conversation_id == conversation_id,
            )
            .order_by(MessageModel.created_at.desc(), MessageModel.id.desc())
            .limit(1)
        )
        return await self._session.scalar(stmt)

    async def _load_messages(self, conversation_id: str) -> list[MessageModel]:
        stmt = (
            select(MessageModel)
            .where(MessageModel.conversation_id == conversation_id)
            .order_by(MessageModel.created_at.asc(), MessageModel.id.asc())
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def _history_for_prompt(
        self,
        *,
        user_message_id: str,
        conversation_id: str,
    ) -> list[dict[str, str]]:
        """Return completed messages before the target user message."""
        rows = await self._load_messages(conversation_id)
        history: list[dict[str, str]] = []
        for row in rows:
            if row.id == user_message_id:
                break
            if row.status != MessageStatus.COMPLETED:
                continue
            if row.role not in (MessageRole.USER, MessageRole.CHARACTER):
                continue
            if row.message_type != MessageType.MESSAGE:
                continue
            history.append({"role": row.role.value, "content": row.content})
        return history

    @staticmethod
    def _to_dto(message: MessageModel) -> MessageDTO:
        error: ErrorObject | None = None
        if message.error_code is not None or message.error_message is not None:
            error = ErrorObject(
                code=message.error_code or "unknown_error",
                message=message.error_message or "Произошла ошибка.",
            )

        message_type = message.message_type
        type_value = (
            message_type.value
            if isinstance(message_type, MessageType)
            else str(message_type or MessageType.MESSAGE.value)
        )

        return MessageDTO(
            id=message.id,
            role=message.role.value,
            content=message.content,
            status=message.status.value,
            type=type_value,  # type: ignore[arg-type]
            created_at=message.created_at,
            reply_to_message_id=message.reply_to_message_id,
            error=error,
            source_name=message.source_name,
            original_url=message.original_url,
            title=message.title,
            summary=message.summary,
            is_fiction=message.is_fiction,
        )
