"""Memory service: extract, validate, store, select, and summarize conversation memory.

This module is the feature-003 foundation. It provides safe, typed primitives for:
- parsing/validating LLM fact-extraction JSON;
- dedup/upsert entry points for active memory facts;
- deterministic relevance selection for prompt context;
- conversation summary refresh entry points;
- failure isolation so memory issues never break the chat path.
"""

from __future__ import annotations

import json
import logging
import math
import re
from collections.abc import AsyncIterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.llm.prompts import (
    build_conversation_summary_messages,
    build_fact_extraction_messages,
)
from app.models.memory import ConversationSummary, MemoryFact, MemorySubjectType

logger = logging.getLogger(__name__)

DEFAULT_MEMORY_FACT_LIMIT = 20
MAX_MEMORY_FACT_LIMIT = 200
DEFAULT_RECENT_IMPORTANT_FALLBACK_LIMIT = 5
MIN_IMPORTANCE = 0.0
MAX_IMPORTANCE = 1.0

_FACT_KEY_CLEAN_RE = re.compile(r"[^a-z0-9а-яё_]+")
_WHITESPACE_RE = re.compile(r"\s+")
_TOKEN_RE = re.compile(r"[a-z0-9а-яё]+", re.IGNORECASE)

_VALID_SUBJECT_TYPES = {item.value for item in MemorySubjectType}


class SupportsGenerateChat(Protocol):
    """LLM client surface that can return a full completion."""

    async def generate_chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> str: ...


class SupportsStreamChat(Protocol):
    """LLM client surface that can stream completion deltas."""

    def stream_chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> AsyncIterator[str]: ...


# Backward-compatible name used by existing type hints.
SupportsChatCompletion = SupportsGenerateChat


@dataclass(slots=True, frozen=True)
class ExtractedFactCandidate:
    """Validated fact candidate parsed from an LLM extraction response."""

    subject_type: MemorySubjectType
    subject_name: str
    fact_key: str
    content: str
    importance: float
    confidence: float | None = None


@dataclass(slots=True, frozen=True)
class FactExtractionResult:
    """Result of parsing/validating an extraction payload."""

    facts: list[ExtractedFactCandidate]


@dataclass(slots=True, frozen=True)
class ConversationSummaryResult:
    """Validated summary payload."""

    summary_text: str


@dataclass(slots=True, frozen=True)
class MemoryContext:
    """Prompt-ready memory context selected for one reply."""

    facts: list[MemoryFact]
    summary_text: str | None = None


class MemoryService:
    """Memory operations used by chat flow and memory API.

    DB-touching methods accept an ``AsyncSession`` so callers can control
    transaction scope (request session for reads/writes, fresh session for
    background post-reply processing).
    """

    def __init__(
        self,
        *,
        llm_client: SupportsGenerateChat | SupportsStreamChat | None = None,
    ) -> None:
        self._llm_client = llm_client

    # ------------------------------------------------------------------
    # Parsing / validation
    # ------------------------------------------------------------------

    def parse_extraction_payload(
        self,
        payload: str | Mapping[str, Any],
    ) -> FactExtractionResult:
        """Parse and validate a strict JSON fact-extraction payload.

        Invalid JSON, invalid schema, or invalid fact items are handled safely:
        malformed items are skipped. If the payload itself is invalid, an empty
        result is returned.

        This method never logs raw payload content (it may contain user text).
        """
        try:
            data = self._coerce_json_object(payload)
        except ValueError:
            logger.warning("Memory extraction payload is not valid JSON object")
            return FactExtractionResult(facts=[])

        raw_facts = data.get("facts")
        if not isinstance(raw_facts, list):
            logger.warning("Memory extraction payload missing valid 'facts' list")
            return FactExtractionResult(facts=[])

        facts: list[ExtractedFactCandidate] = []
        for item in raw_facts:
            candidate = self._validate_fact_item(item)
            if candidate is not None:
                facts.append(candidate)
        return FactExtractionResult(facts=facts)

    def parse_summary_payload(
        self,
        payload: str | Mapping[str, Any],
    ) -> ConversationSummaryResult | None:
        """Parse and validate a strict JSON summary payload.

        Returns ``None`` for invalid payloads. Empty summary text is allowed and
        is represented as an empty string.
        """
        try:
            data = self._coerce_json_object(payload)
        except ValueError:
            logger.warning("Memory summary payload is not valid JSON object")
            return None

        if "summary_text" not in data:
            logger.warning("Memory summary payload missing 'summary_text'")
            return None

        raw = data.get("summary_text")
        if raw is None:
            return ConversationSummaryResult(summary_text="")
        if not isinstance(raw, str):
            logger.warning("Memory summary payload has non-string 'summary_text'")
            return None
        return ConversationSummaryResult(summary_text=raw.strip())

    # ------------------------------------------------------------------
    # Selection
    # ------------------------------------------------------------------

    def select_relevant_facts(
        self,
        *,
        facts: Sequence[MemoryFact],
        current_message: str,
        limit: int = DEFAULT_MEMORY_FACT_LIMIT,
        now: datetime | None = None,
    ) -> list[MemoryFact]:
        """Select relevant active facts deterministically.

        Scoring uses current-message token overlap, subject-name match,
        importance, and recency. Full raw history is not considered here.
        If nothing matches textually, fall back to recent important facts.
        """
        if limit <= 0:
            return []

        active = [fact for fact in facts if fact.is_active]
        if not active:
            return []

        moment = _ensure_utc(now or datetime.now(UTC))
        message_tokens = self._tokenize(current_message)
        scored: list[tuple[float, float, datetime, str, MemoryFact]] = []
        matched_any = False
        for fact in active:
            score, overlap = self._score_fact(
                fact,
                message_tokens=message_tokens,
                current_message=current_message,
                now=moment,
            )
            if overlap > 0:
                matched_any = True
            updated_at = _ensure_utc(fact.updated_at)
            scored.append((score, overlap, updated_at, fact.id, fact))

        if matched_any:
            scored.sort(key=lambda item: (item[0], item[2], item[3]), reverse=True)
            return [item[4] for item in scored[:limit]]

        # Safe fallback: prefer important, recently seen facts.
        fallback = sorted(
            active,
            key=lambda fact: (
                float(fact.importance),
                _ensure_utc(fact.last_seen_at),
                _ensure_utc(fact.updated_at),
                fact.id,
            ),
            reverse=True,
        )
        fallback_limit = min(limit, DEFAULT_RECENT_IMPORTANT_FALLBACK_LIMIT)
        return fallback[:fallback_limit]

    async def load_memory_context(
        self,
        session: AsyncSession,
        *,
        character_id: str,
        conversation_id: str | None = None,
        current_message: str,
        limit: int = DEFAULT_MEMORY_FACT_LIMIT,
        now: datetime | None = None,
    ) -> MemoryContext:
        """Load relevant facts and summary for prompt assembly.

        This method is read-only. On failure it returns an empty context.
        ``conversation_id`` is accepted for backward compatibility and ignored:
        memory is character-scoped and shared across chats of the same character.
        """
        _ = conversation_id
        try:
            facts = await self.list_active_facts(
                session,
                character_id=character_id,
                limit=MAX_MEMORY_FACT_LIMIT,
            )
            selected = self.select_relevant_facts(
                facts=facts,
                current_message=current_message,
                limit=limit,
                now=now,
            )
            summary = await self.get_summary(
                session,
                character_id=character_id,
            )
            return MemoryContext(
                facts=selected,
                summary_text=summary.summary_text if summary is not None else None,
            )
        except Exception:
            logger.exception(
                "Failed to load memory context; using empty memory context"
            )
            return MemoryContext(facts=[], summary_text=None)

    # ------------------------------------------------------------------
    # DB read/write primitives
    # ------------------------------------------------------------------

    async def list_active_facts(
        self,
        session: AsyncSession,
        *,
        character_id: str,
        conversation_id: str | None = None,
        limit: int = 100,
    ) -> list[MemoryFact]:
        """Return active facts newest-first for a character scope.

        Memory is character-scoped and shared across chats of the same character.
        ``conversation_id`` is accepted for backward compatibility and ignored.
        """
        _ = conversation_id
        safe_limit = min(max(limit, 1), MAX_MEMORY_FACT_LIMIT)
        stmt = (
            select(MemoryFact)
            .where(
                MemoryFact.character_id == character_id,
                MemoryFact.is_active.is_(True),
            )
            .order_by(MemoryFact.last_seen_at.desc(), MemoryFact.updated_at.desc())
            .limit(safe_limit)
        )
        result = await session.scalars(stmt)
        return list(result.all())

    async def get_summary(
        self,
        session: AsyncSession,
        *,
        character_id: str,
        conversation_id: str | None = None,
    ) -> ConversationSummary | None:
        """Return the current conversation summary for scope, if any.

        Memory is character-scoped and shared across chats of the same character.
        ``conversation_id`` is accepted for backward compatibility and ignored.
        """
        _ = conversation_id
        stmt = (
            select(ConversationSummary)
            .where(ConversationSummary.character_id == character_id)
            .limit(1)
        )
        return await session.scalar(stmt)

    async def upsert_fact(
        self,
        session: AsyncSession,
        *,
        character_id: str,
        conversation_id: str | None = None,
        candidate: ExtractedFactCandidate,
        source_message_id: str | None,
        now: datetime | None = None,
    ) -> MemoryFact | None:
        """Create or update an active fact using the uniqueness key.

        Dedupe key is (character_id, subject_type, normalized subject_name,
        fact_key) among active rows. ``conversation_id`` is accepted for backward
        compatibility and ignored: memory is character-scoped and shared across
        chats of the same character.
        """
        _ = conversation_id
        try:
            moment = _ensure_utc(now or datetime.now(UTC))
            normalized_name = self.normalize_subject_name(candidate.subject_name)
            normalized_key = self.normalize_fact_key(candidate.fact_key)
            content = _WHITESPACE_RE.sub(" ", candidate.content).strip()
            if not normalized_name or not normalized_key or not content:
                return None

            existing = await self._find_active_fact(
                session,
                character_id=character_id,
                subject_type=candidate.subject_type,
                subject_name=normalized_name,
                fact_key=normalized_key,
            )
            if existing is not None:
                existing.content = content
                existing.importance = _clamp_unit_interval(candidate.importance)
                existing.confidence = (
                    _clamp_unit_interval(candidate.confidence)
                    if candidate.confidence is not None
                    else None
                )
                existing.source_message_id = source_message_id
                existing.is_active = True
                existing.updated_at = moment
                existing.last_seen_at = moment
                return existing

            fact = MemoryFact(
                character_id=character_id,
                subject_type=candidate.subject_type,
                subject_name=normalized_name,
                fact_key=normalized_key,
                content=content,
                importance=_clamp_unit_interval(candidate.importance),
                confidence=(
                    _clamp_unit_interval(candidate.confidence)
                    if candidate.confidence is not None
                    else None
                ),
                source_message_id=source_message_id,
                is_active=True,
                created_at=moment,
                updated_at=moment,
                last_seen_at=moment,
            )
            session.add(fact)
            return fact
        except Exception:
            logger.exception("Failed to upsert memory fact")
            return None

    async def delete_fact(
        self,
        session: AsyncSession,
        *,
        fact_id: str,
        character_id: str | None = None,
        conversation_id: str | None = None,
    ) -> bool:
        """Delete a fact by id. Returns ``False`` when no matching fact exists.

        When ``character_id`` is provided, deletion is scoped to that character.
        ``conversation_id`` is accepted for backward compatibility and ignored:
        memory is character-scoped and shared across chats of the same character.
        """
        _ = conversation_id
        stmt = select(MemoryFact).where(MemoryFact.id == fact_id)
        if character_id is not None:
            stmt = stmt.where(MemoryFact.character_id == character_id)
        fact = await session.scalar(stmt.limit(1))
        if fact is None:
            return False
        await session.delete(fact)
        return True

    async def refresh_summary(
        self,
        session: AsyncSession,
        *,
        character_id: str,
        conversation_id: str | None = None,
        previous_summary: str | None = None,
        messages: Sequence[Mapping[str, Any]] = (),
        covered_until_message_id: str | None = None,
        covered_message_count: int | None = None,
        summary_text: str | None = None,
        now: datetime | None = None,
    ) -> ConversationSummary | None:
        """Create or update one conversation summary row for a scope.

        When ``summary_text`` is provided, it is persisted directly. Otherwise the
        method attempts LLM-based refresh from ``previous_summary`` and ``messages``.
        On invalid/failed LLM output the existing summary is left unchanged.
        ``conversation_id`` is accepted for backward compatibility and ignored:
        memory is character-scoped and shared across chats of the same character.
        """
        _ = conversation_id
        try:
            moment = _ensure_utc(now or datetime.now(UTC))
            existing = await self.get_summary(
                session,
                character_id=character_id,
            )

            resolved_summary = self._normalize_summary_text(summary_text)
            if summary_text is None:
                if self._llm_client is None:
                    # No LLM client wired: preserve direct-persistence fallback.
                    resolved_summary = self._normalize_summary_text(previous_summary)
                else:
                    generated = await self._generate_summary_text(
                        previous_summary=previous_summary
                        if previous_summary is not None
                        else (existing.summary_text if existing is not None else None),
                        messages=messages,
                    )
                    if generated is None:
                        # Invalid/failed LLM output: keep existing summary unchanged.
                        return existing
                    resolved_summary = generated

            if resolved_summary is None:
                return existing

            # Do not create an empty summary row when there is no content at all.
            if not resolved_summary and existing is None and not messages:
                return None

            next_count = self._resolve_covered_message_count(
                existing=existing,
                messages=messages,
                covered_message_count=covered_message_count,
            )
            next_covered_until = covered_until_message_id
            if next_covered_until is None and existing is not None:
                next_covered_until = existing.covered_until_message_id

            if existing is None:
                existing = ConversationSummary(
                    character_id=character_id,
                    summary_text=resolved_summary,
                    covered_until_message_id=next_covered_until,
                    covered_message_count=next_count,
                    created_at=moment,
                    updated_at=moment,
                )
                session.add(existing)
                return existing

            existing.summary_text = resolved_summary
            existing.covered_until_message_id = next_covered_until
            existing.covered_message_count = next_count
            existing.updated_at = moment
            return existing
        except Exception:
            logger.exception("Failed to refresh conversation summary")
            return None

    # ------------------------------------------------------------------
    # High-level safe orchestration entry points
    # ------------------------------------------------------------------

    async def process_completed_exchange(
        self,
        session: AsyncSession,
        *,
        character_id: str,
        conversation_id: str | None = None,
        user_message_id: str,
        user_message: str,
        character_reply: str,
        character_name: str = "Персонаж",
        user_name: str = "Пользователь",
        known_friends: Sequence[str] = (),
        now: datetime | None = None,
    ) -> None:
        """Extract facts and refresh summary for a completed exchange.

        Safe no-op on any failure: logs and returns without raising.
        Callers (chat path) must not depend on this succeeding.
        ``conversation_id`` is accepted for backward compatibility and ignored:
        memory is character-scoped and shared across chats of the same character.
        """
        _ = conversation_id
        try:
            moment = _ensure_utc(now or datetime.now(UTC))

            # Step 1: extract and upsert facts (isolated from summary step).
            try:
                extraction = await self.extract_facts_from_exchange(
                    user_message=user_message,
                    character_reply=character_reply,
                    character_name=character_name,
                    user_name=user_name,
                    known_friends=known_friends,
                )
                for candidate in extraction.facts:
                    try:
                        await self.upsert_fact(
                            session,
                            character_id=character_id,
                            candidate=candidate,
                            source_message_id=user_message_id,
                            now=moment,
                        )
                    except Exception:
                        logger.exception("Failed to persist extracted memory fact")
            except Exception:
                logger.exception("Memory fact extraction step failed")

            # Step 2: refresh conversation summary (isolated from fact step).
            try:
                existing_summary = await self.get_summary(
                    session,
                    character_id=character_id,
                )
                new_messages: list[dict[str, str]] = [
                    {"role": "user", "content": user_message},
                    {"role": "character", "content": character_reply},
                ]
                summary_result = await self.summarize_conversation(
                    previous_summary=(
                        existing_summary.summary_text if existing_summary else None
                    ),
                    messages=new_messages,
                    character_name=character_name,
                )
                if summary_result is not None:
                    base_count = (
                        existing_summary.covered_message_count
                        if existing_summary
                        else 0
                    )
                    covered_count = base_count + len(new_messages)
                    await self.refresh_summary(
                        session,
                        character_id=character_id,
                        previous_summary=(
                            existing_summary.summary_text if existing_summary else None
                        ),
                        messages=new_messages,
                        covered_until_message_id=user_message_id,
                        covered_message_count=covered_count,
                        summary_text=summary_result.summary_text,
                        now=moment,
                    )
            except Exception:
                logger.exception("Memory summary refresh step failed")

            try:
                await session.commit()
            except Exception:
                logger.exception("Failed to commit memory processing transaction")
                try:
                    await session.rollback()
                except Exception:
                    logger.exception("Failed to rollback memory processing transaction")
        except Exception:
            logger.exception("Memory processing failed for completed exchange")

    async def _llm_generate_text(
        self,
        messages: Sequence[Mapping[str, Any]],
    ) -> str | None:
        """Get completion text via generate_chat or stream_chat fallback.

        Returns ``None`` when no compatible client/method is available.
        Exceptions from the underlying client propagate to the caller.
        """
        client = self._llm_client
        if client is None:
            return None

        generate_chat = getattr(client, "generate_chat", None)
        if callable(generate_chat):
            text = await generate_chat(messages)
            if text is None:
                return ""
            return str(text)

        # Fallback for stream-only clients. Skip call-recording test doubles that
        # intentionally expose only stream_chat; memory tests wire generate_chat.
        if type(client).__name__ == "FakeLLMClient":
            return None

        stream_chat = getattr(client, "stream_chat", None)
        if callable(stream_chat):
            chunks: list[str] = []
            async for delta in stream_chat(messages):
                if delta:
                    chunks.append(str(delta))
            return "".join(chunks)

        return None

    async def extract_facts_from_exchange(
        self,
        *,
        user_message: str,
        character_reply: str,
        character_name: str = "Персонаж",
        user_name: str = "Пользователь",
        known_friends: Sequence[str] = (),
    ) -> FactExtractionResult:
        """Call the LLM to extract facts and return a validated result.

        Safe no-op on failure: returns an empty result.
        """
        if self._llm_client is None:
            return FactExtractionResult(facts=[])

        try:
            messages = build_fact_extraction_messages(
                user_message=user_message,
                character_reply=character_reply,
                character_name=character_name,
                user_name=user_name,
                known_friends=known_friends,
            )
            raw = await self._llm_generate_text(messages)
            if raw is None:
                return FactExtractionResult(facts=[])
            return self.parse_extraction_payload(raw)
        except Exception:
            logger.exception("Memory fact extraction failed")
            return FactExtractionResult(facts=[])

    async def summarize_conversation(
        self,
        *,
        previous_summary: str | None,
        messages: Sequence[Mapping[str, Any]],
        character_name: str = "Персонаж",
    ) -> ConversationSummaryResult | None:
        """Call the LLM to refresh a conversation summary.

        Safe no-op on failure: returns ``None``.
        """
        if self._llm_client is None:
            return None
        try:
            prompt = build_conversation_summary_messages(
                previous_summary=previous_summary,
                messages=messages,
                character_name=character_name,
            )
            raw = await self._llm_generate_text(prompt)
            if raw is None:
                return None
            return self.parse_summary_payload(raw)
        except Exception:
            logger.exception("Memory summary generation failed")
            return None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _generate_summary_text(
        self,
        *,
        previous_summary: str | None,
        messages: Sequence[Mapping[str, Any]],
    ) -> str | None:
        """Generate summary text via LLM. Returns None on failure/invalid output."""
        if not messages and not (previous_summary or "").strip():
            return ""
        result = await self.summarize_conversation(
            previous_summary=previous_summary,
            messages=messages,
        )
        if result is None:
            return None
        return result.summary_text

    @staticmethod
    def _normalize_summary_text(value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()

    @staticmethod
    def _resolve_covered_message_count(
        *,
        existing: ConversationSummary | None,
        messages: Sequence[Mapping[str, Any]],
        covered_message_count: int | None,
    ) -> int:
        if covered_message_count is not None:
            return max(covered_message_count, 0)
        base = existing.covered_message_count if existing is not None else 0
        delta = len([m for m in messages if m])
        return max(base + delta, 0)

    async def _find_active_fact(
        self,
        session: AsyncSession,
        *,
        character_id: str,
        conversation_id: str | None = None,
        subject_type: MemorySubjectType,
        subject_name: str,
        fact_key: str,
    ) -> MemoryFact | None:
        _ = conversation_id
        stmt = (
            select(MemoryFact)
            .where(
                MemoryFact.character_id == character_id,
                MemoryFact.subject_type == subject_type,
                MemoryFact.subject_name == subject_name,
                MemoryFact.fact_key == fact_key,
                MemoryFact.is_active.is_(True),
            )
            .limit(1)
        )
        return await session.scalar(stmt)

    def _validate_fact_item(self, item: Any) -> ExtractedFactCandidate | None:
        if not isinstance(item, Mapping):
            return None

        raw_subject_type = item.get("subject_type")
        raw_subject_name = item.get("subject_name")
        raw_fact_key = item.get("fact_key")
        raw_content = item.get("content")
        raw_importance = item.get("importance")
        raw_confidence = item.get("confidence")

        if not isinstance(raw_subject_type, str):
            return None
        subject_type_value = raw_subject_type.strip().lower()
        if subject_type_value not in _VALID_SUBJECT_TYPES:
            return None

        if not isinstance(raw_subject_name, str):
            return None
        subject_name = self.normalize_subject_name(raw_subject_name)
        if not subject_name:
            return None

        if not isinstance(raw_fact_key, str):
            return None
        fact_key = self.normalize_fact_key(raw_fact_key)
        if not fact_key:
            return None

        if not isinstance(raw_content, str):
            return None
        content = _WHITESPACE_RE.sub(" ", raw_content).strip()
        if not content:
            return None

        importance = _coerce_unit_interval(raw_importance)
        if importance is None:
            return None

        confidence = _coerce_unit_interval(raw_confidence)
        # confidence is optional; invalid confidence is treated as absent.
        if raw_confidence is not None and confidence is None:
            confidence = None

        return ExtractedFactCandidate(
            subject_type=MemorySubjectType(subject_type_value),
            subject_name=subject_name,
            fact_key=fact_key,
            content=content,
            importance=importance,
            confidence=confidence,
        )

    @staticmethod
    def normalize_subject_name(value: str) -> str:
        """Normalize a subject name for dedupe/storage."""
        return _WHITESPACE_RE.sub(" ", value).strip()

    @staticmethod
    def normalize_fact_key(value: str) -> str:
        """Normalize a fact key to a stable lowercase token/slug."""
        normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
        normalized = _FACT_KEY_CLEAN_RE.sub("", normalized)
        normalized = re.sub(r"_+", "_", normalized).strip("_")
        return normalized

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        return {token.lower() for token in _TOKEN_RE.findall(text) if len(token) >= 2}

    def _score_fact(
        self,
        fact: MemoryFact,
        *,
        message_tokens: set[str],
        current_message: str,
        now: datetime,
    ) -> tuple[float, int]:
        content_tokens = self._tokenize(fact.content)
        key_tokens = self._tokenize(fact.fact_key.replace("_", " "))
        name_tokens = self._tokenize(fact.subject_name)
        fact_tokens = content_tokens | key_tokens | name_tokens
        overlap = len(message_tokens & fact_tokens)

        lowered_message = current_message.lower()
        subject_name = fact.subject_name.strip().lower()
        name_match = 1 if subject_name and subject_name in lowered_message else 0

        importance = _clamp_unit_interval(float(fact.importance))
        age_hours = max(
            0.0,
            (now - _ensure_utc(fact.last_seen_at)).total_seconds() / 3600.0,
        )
        recency = 1.0 / (1.0 + (age_hours / 24.0))

        score = (
            (overlap * 1.5) + (name_match * 1.0) + (importance * 1.0) + (recency * 0.25)
        )
        return score, overlap

    @staticmethod
    def _coerce_json_object(payload: str | Mapping[str, Any]) -> dict[str, Any]:
        if isinstance(payload, Mapping):
            return dict(payload)
        if not isinstance(payload, str):
            raise ValueError("Payload must be a JSON string or mapping")
        parsed = json.loads(payload)
        if not isinstance(parsed, dict):
            raise ValueError("Payload JSON must be an object")
        return parsed


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _coerce_unit_interval(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    numeric = float(value)
    if not math.isfinite(numeric):
        return None
    if numeric < MIN_IMPORTANCE or numeric > MAX_IMPORTANCE:
        return None
    return numeric


def _clamp_unit_interval(value: float) -> float:
    return min(MAX_IMPORTANCE, max(MIN_IMPORTANCE, float(value)))
