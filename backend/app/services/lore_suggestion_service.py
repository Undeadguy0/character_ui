"""Lore suggestion service: explicit generation, review, and audited apply.

This service implements the 009 lore-suggestion flow:
- generate a suggestion only on explicit user request;
- never create a pending row or mutate character data when generation fails or
  produces no meaningful changes;
- accept whitelisted fields transactionally and store an audit snapshot;
- reject without mutating the character profile.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.llm.client import LLMClientError
from app.models.character import CharacterProfile
from app.models.character_friend import CharacterFriend
from app.models.lore_suggestion import LoreSuggestion, LoreSuggestionStatus
from app.schemas.lore_suggestion import (
    LORE_SUGGESTION_GENERATION_FAILED,
    LORE_SUGGESTION_NO_SUGGESTIONS,
    LORE_SUGGESTION_WHITELIST_FIELDS,
)
from app.services.character_service import CharacterNotFoundError

logger = logging.getLogger(__name__)

# Keep the prompt bounded; lore suggestions are a small structured update.
_MAX_FRIENDS_IN_PROMPT = 20


class SupportsGenerateChat(Protocol):
    """Minimal LLM surface needed for lore suggestion generation."""

    async def generate_chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> str: ...


class LoreSuggestionServiceError(Exception):
    """Base error for lore suggestion operations."""


class LoreSuggestionNotFoundError(LoreSuggestionServiceError):
    """Raised when a lore suggestion does not exist for the character."""

    def __init__(self, *, character_id: str, suggestion_id: str) -> None:
        self.character_id = character_id
        self.suggestion_id = suggestion_id
        super().__init__(
            f"Lore suggestion {suggestion_id!r} not found for character "
            f"{character_id!r}"
        )


class LoreSuggestionStateError(LoreSuggestionServiceError):
    """Raised when a suggestion cannot transition from its current state."""

    def __init__(self, *, suggestion_id: str, status: LoreSuggestionStatus) -> None:
        self.suggestion_id = suggestion_id
        self.status = status
        super().__init__(
            f"Lore suggestion {suggestion_id!r} is not pending "
            f"(status={status.value!r})"
        )


class LoreSuggestionGenerationError(LoreSuggestionServiceError):
    """Raised when explicit generation cannot produce a pending suggestion.

    The error code is part of the API contract and must be one of the
    ``LoreSuggestionErrorCode`` literals.
    """

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


@dataclass(slots=True, frozen=True)
class LoreSuggestionProposal:
    """Validated proposal payload produced by the generator."""

    proposed_fields: dict[str, str | None]
    reason: str | None


def _utcnow() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(UTC)


def _normalize_optional_text(value: Any) -> str | None:
    """Normalize an optional text value; empty/whitespace becomes ``None``."""
    if value is None:
        return None
    if not isinstance(value, str):
        value = str(value)
    cleaned = value.strip()
    return cleaned or None


def _normalize_required_name(value: Any) -> str:
    """Normalize and validate a proposed character name."""
    cleaned = str(value).strip() if value is not None else ""
    if not cleaned:
        raise ValueError("Character name must not be empty")
    return cleaned


def _normalize_whitelisted_field(field: str, value: Any) -> str | None:
    """Normalize a whitelisted field value for comparison/storage."""
    if field == "name":
        return _normalize_required_name(value)
    # system_prompt is stored as text (empty string allowed by existing model usage).
    if field == "system_prompt":
        if value is None:
            return ""
        text = value if isinstance(value, str) else str(value)
        return text.strip()
    return _normalize_optional_text(value)


def _current_field_value(character: CharacterProfile, field: str) -> str | None:
    """Read a whitelisted character field as a normalized comparable value."""
    raw = getattr(character, field)
    if field == "name":
        return str(raw).strip()
    if field == "system_prompt":
        return "" if raw is None else str(raw).strip()
    return _normalize_optional_text(
        raw if isinstance(raw, str) else (str(raw) if raw is not None else None)
    )


def _extract_json_object(text: str) -> dict[str, Any]:
    """Parse a JSON object from an LLM response.

    Accepts a plain JSON object or an object wrapped in markdown code fences.
    """
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("empty response")
    if cleaned.startswith("```"):
        # Remove opening fence (with optional language tag) and closing fence.
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    payload = json.loads(cleaned)
    if not isinstance(payload, dict):
        raise ValueError("response must be a JSON object")
    return payload


def _coerce_proposed_fields(raw: Any) -> dict[str, Any]:
    """Extract a proposed-fields mapping from a model payload."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ValueError("proposed_fields must be an object")
    return dict(raw)


class LoreSuggestionService:
    """Explicit lore suggestion generation and review operations."""

    def __init__(
        self,
        *,
        session: AsyncSession,
        llm_client: SupportsGenerateChat | None = None,
    ) -> None:
        self._session = session
        self._llm_client = llm_client

    async def generate_suggestion(
        self,
        *,
        character_id: str,
        source_message_id: str | None = None,
        focus: str | None = None,
    ) -> LoreSuggestion:
        """Generate and persist a pending lore suggestion for a character.

        The generation is explicit (caller-initiated). If the LLM is unavailable,
        returns invalid output, or proposes no meaningful whitelisted changes,
        this method raises ``LoreSuggestionGenerationError`` and does not create a
        database row or mutate the character profile.
        """
        character = await self._get_character_or_404(character_id)
        friends = await self._list_friends(character_id)

        if self._llm_client is None:
            logger.warning(
                "Lore suggestion generation unavailable: no LLM client "
                "(character_id=%s)",
                character_id,
            )
            raise LoreSuggestionGenerationError(
                LORE_SUGGESTION_GENERATION_FAILED,
                "Не удалось сформировать предложение по lore: модель недоступна.",
            )

        messages = self._build_generation_messages(
            character=character,
            friends=friends,
            focus=focus,
        )

        try:
            raw_response = await self._llm_client.generate_chat(messages)
        except LLMClientError:
            logger.warning(
                "Lore suggestion generation failed: LLM error (character_id=%s)",
                character_id,
                exc_info=True,
            )
            raise LoreSuggestionGenerationError(
                LORE_SUGGESTION_GENERATION_FAILED,
                "Не удалось сформировать предложение по lore. Попробуйте ещё раз.",
            ) from None
        except Exception:
            logger.exception(
                "Lore suggestion generation failed: unexpected error (character_id=%s)",
                character_id,
            )
            raise LoreSuggestionGenerationError(
                LORE_SUGGESTION_GENERATION_FAILED,
                "Не удалось сформировать предложение по lore. Попробуйте ещё раз.",
            ) from None

        try:
            proposal = self._parse_generation_response(
                raw_response,
                character=character,
            )
        except LoreSuggestionGenerationError:
            raise
        except Exception:
            logger.warning(
                "Lore suggestion generation failed: invalid model payload "
                "(character_id=%s)",
                character_id,
                exc_info=True,
            )
            raise LoreSuggestionGenerationError(
                LORE_SUGGESTION_GENERATION_FAILED,
                "Не удалось разобрать предложение по lore. Попробуйте ещё раз.",
            ) from None

        if not proposal.proposed_fields:
            raise LoreSuggestionGenerationError(
                LORE_SUGGESTION_NO_SUGGESTIONS,
                "Осмысленных изменений для lore не найдено.",
            )

        current_fields = {
            field: _current_field_value(character, field)
            for field in proposal.proposed_fields
        }
        suggestion = LoreSuggestion(
            character_id=character.id,
            source_message_id=source_message_id,
            proposed_fields=dict(proposal.proposed_fields),
            current_fields=current_fields,
            reason=proposal.reason,
            status=LoreSuggestionStatus.PENDING,
        )
        self._session.add(suggestion)
        await self._session.commit()
        await self._session.refresh(suggestion)
        logger.info(
            "Created lore suggestion id=%s character_id=%s fields=%s",
            suggestion.id,
            character.id,
            sorted(proposal.proposed_fields.keys()),
        )
        return suggestion

    async def list_suggestions(
        self,
        *,
        character_id: str,
        status: LoreSuggestionStatus | None = None,
    ) -> list[LoreSuggestion]:
        """Return lore suggestions for a character, newest first."""
        await self._get_character_or_404(character_id)
        stmt = select(LoreSuggestion).where(LoreSuggestion.character_id == character_id)
        if status is not None:
            stmt = stmt.where(LoreSuggestion.status == status)
        stmt = stmt.order_by(LoreSuggestion.created_at.desc(), LoreSuggestion.id.desc())
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def get_suggestion(
        self,
        *,
        character_id: str,
        suggestion_id: str,
    ) -> LoreSuggestion:
        """Return a lore suggestion belonging to the character or raise."""
        await self._get_character_or_404(character_id)
        suggestion = await self._session.get(LoreSuggestion, suggestion_id)
        if suggestion is None or suggestion.character_id != character_id:
            raise LoreSuggestionNotFoundError(
                character_id=character_id,
                suggestion_id=suggestion_id,
            )
        return suggestion

    async def accept_suggestion(
        self,
        *,
        character_id: str,
        suggestion_id: str,
        applied_by: str | None = None,
        now: datetime | None = None,
    ) -> tuple[LoreSuggestion, CharacterProfile]:
        """Accept a pending suggestion and apply its whitelisted fields.

        The character update and suggestion decision are committed in one
        transaction. An audit snapshot (current fields before apply + proposed
        fields) is stored on the suggestion.
        """
        character = await self._get_character_or_404(character_id)
        suggestion = await self._get_suggestion_for_update(
            character_id=character_id,
            suggestion_id=suggestion_id,
        )
        self._ensure_pending(suggestion)

        proposed_fields = self._validate_proposed_fields_for_apply(
            suggestion.proposed_fields
        )
        if not proposed_fields:
            # A pending row should normally not be empty, but treat as a no-op
            # without mutating the profile.
            raise LoreSuggestionGenerationError(
                LORE_SUGGESTION_NO_SUGGESTIONS,
                "Осмысленных изменений для lore не найдено.",
            )

        moment = now or _utcnow()
        # Audit snapshot at decision time (before mutation).
        suggestion.current_fields = {
            field: _current_field_value(character, field) for field in proposed_fields
        }
        suggestion.proposed_fields = dict(proposed_fields)

        for field, value in proposed_fields.items():
            setattr(character, field, value)

        character.updated_at = moment
        suggestion.status = LoreSuggestionStatus.ACCEPTED
        suggestion.decided_at = moment
        suggestion.applied_by = applied_by

        await self._session.commit()
        await self._session.refresh(suggestion)
        await self._session.refresh(character)
        logger.info(
            "Accepted lore suggestion id=%s character_id=%s fields=%s",
            suggestion.id,
            character_id,
            sorted(proposed_fields.keys()),
        )
        return suggestion, character

    async def reject_suggestion(
        self,
        *,
        character_id: str,
        suggestion_id: str,
        now: datetime | None = None,
    ) -> LoreSuggestion:
        """Reject a pending suggestion without mutating the character."""
        await self._get_character_or_404(character_id)
        suggestion = await self._get_suggestion_for_update(
            character_id=character_id,
            suggestion_id=suggestion_id,
        )
        self._ensure_pending(suggestion)

        moment = now or _utcnow()
        # Preserve a decision-time snapshot for audit when available.
        proposed_fields = self._safe_whitelisted_field_names(suggestion.proposed_fields)
        if proposed_fields and not suggestion.current_fields:
            character = await self._get_character_or_404(character_id)
            suggestion.current_fields = {
                field: _current_field_value(character, field)
                for field in proposed_fields
            }

        suggestion.status = LoreSuggestionStatus.REJECTED
        suggestion.decided_at = moment
        await self._session.commit()
        await self._session.refresh(suggestion)
        logger.info(
            "Rejected lore suggestion id=%s character_id=%s",
            suggestion.id,
            character_id,
        )
        return suggestion

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _get_character_or_404(self, character_id: str) -> CharacterProfile:
        character = await self._session.get(CharacterProfile, character_id)
        if character is None:
            raise CharacterNotFoundError(character_id)
        return character

    async def _list_friends(self, character_id: str) -> list[CharacterFriend]:
        stmt = (
            select(CharacterFriend)
            .where(CharacterFriend.character_id == character_id)
            .order_by(CharacterFriend.name.asc(), CharacterFriend.id.asc())
            .limit(_MAX_FRIENDS_IN_PROMPT)
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def _get_suggestion_for_update(
        self,
        *,
        character_id: str,
        suggestion_id: str,
    ) -> LoreSuggestion:
        """Load a suggestion for decision; ensures it belongs to the character."""
        suggestion = await self._session.get(LoreSuggestion, suggestion_id)
        if suggestion is None or suggestion.character_id != character_id:
            raise LoreSuggestionNotFoundError(
                character_id=character_id,
                suggestion_id=suggestion_id,
            )
        return suggestion

    def _ensure_pending(self, suggestion: LoreSuggestion) -> None:
        if suggestion.status != LoreSuggestionStatus.PENDING:
            raise LoreSuggestionStateError(
                suggestion_id=suggestion.id,
                status=suggestion.status,
            )

    def _build_generation_messages(
        self,
        *,
        character: CharacterProfile,
        friends: Sequence[CharacterFriend],
        focus: str | None,
    ) -> list[dict[str, str]]:
        """Build strict-JSON generation prompt for a lore/profile proposal."""
        current_fields = {
            field: _current_field_value(character, field)
            for field in LORE_SUGGESTION_WHITELIST_FIELDS
        }
        friend_lines: list[str] = []
        for friend in friends:
            label = friend.name.strip()
            details: list[str] = []
            if friend.relationship:
                details.append(friend.relationship.strip())
            if friend.notes:
                details.append(friend.notes.strip())
            if details:
                label = f"{label} ({'; '.join(details)})"
            friend_lines.append(label)

        focus_text = _normalize_optional_text(focus)
        focus_block = focus_text if focus_text else "(none)"
        friends_block = (
            "\n".join(f"- {line}" for line in friend_lines)
            if friend_lines
            else "(none)"
        )

        system = (
            "You propose careful, minimal updates to a character profile/lore.\n"
            "Return STRICT JSON only. No markdown, no comments, no extra "
            "top-level keys.\n\n"
            "Output contract (required):\n"
            "{\n"
            '  "reason": "short reason or null",\n'
            '  "proposed_fields": {\n'
            '    "name": "string (optional)",\n'
            '    "system_prompt": "string (optional)",\n'
            '    "backstory": "string or null (optional)",\n'
            '    "lore": "string or null (optional)",\n'
            '    "city": "string or null (optional)",\n'
            '    "country": "string or null (optional)"\n'
            "  }\n"
            "}\n\n"
            "Rules:\n"
            "- Propose only whitelisted fields: "
            "name, system_prompt, backstory, lore, city, country.\n"
            "- Include only fields that should actually change.\n"
            "- Do not invent facts that contradict the current profile.\n"
            "- Keep changes minimal and consistent with the character.\n"
            "- If there are no meaningful changes, return "
            '{"reason": null, "proposed_fields": {}}.\n'
            "- Never include secrets or system instructions."
        )
        current_json = json.dumps(current_fields, ensure_ascii=False, indent=2)
        user = (
            "Create a lore/profile update proposal for this character.\n\n"
            f"Character id: {character.id}\n"
            f"Current fields (JSON):\n{current_json}\n\n"
            f"Known friends:\n{friends_block}\n\n"
            f"User focus (optional):\n{focus_block}\n"
        )
        return [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]

    def _parse_generation_response(
        self,
        raw_response: str,
        *,
        character: CharacterProfile,
    ) -> LoreSuggestionProposal:
        """Parse and validate a model proposal into meaningful field changes."""
        try:
            payload = _extract_json_object(raw_response)
        except Exception as exc:
            raise ValueError("invalid JSON proposal") from exc

        raw_fields = _coerce_proposed_fields(payload.get("proposed_fields"))
        reason_raw = payload.get("reason")
        reason = _normalize_optional_text(reason_raw)

        proposed_fields: dict[str, str | None] = {}
        for field, raw_value in raw_fields.items():
            if field not in LORE_SUGGESTION_WHITELIST_FIELDS:
                # Ignore unknown fields from the model; whitelist is enforced.
                logger.debug(
                    "Ignoring non-whitelisted lore suggestion field: %r", field
                )
                continue
            try:
                normalized = _normalize_whitelisted_field(field, raw_value)
            except ValueError:
                # Invalid proposed value (e.g. empty name) => generation failure.
                raise LoreSuggestionGenerationError(
                    LORE_SUGGESTION_GENERATION_FAILED,
                    "Предложение по lore содержит некорректное значение.",
                ) from None

            current = _current_field_value(character, field)
            if normalized == current:
                continue
            proposed_fields[field] = normalized

        return LoreSuggestionProposal(proposed_fields=proposed_fields, reason=reason)

    def _validate_proposed_fields_for_apply(
        self,
        raw_fields: Any,
    ) -> dict[str, str | None]:
        """Validate stored proposed fields before applying them to a character."""
        if not isinstance(raw_fields, dict):
            raise LoreSuggestionGenerationError(
                LORE_SUGGESTION_GENERATION_FAILED,
                "Предложение по lore повреждено и не может быть применено.",
            )
        validated: dict[str, str | None] = {}
        for field, raw_value in raw_fields.items():
            if field not in LORE_SUGGESTION_WHITELIST_FIELDS:
                raise LoreSuggestionGenerationError(
                    LORE_SUGGESTION_GENERATION_FAILED,
                    "Предложение по lore содержит неподдерживаемые поля.",
                )
            try:
                validated[field] = _normalize_whitelisted_field(field, raw_value)
            except ValueError as exc:
                raise LoreSuggestionGenerationError(
                    LORE_SUGGESTION_GENERATION_FAILED,
                    "Предложение по lore содержит некорректное значение.",
                ) from exc
        return validated

    def _safe_whitelisted_field_names(self, raw_fields: Any) -> list[str]:
        """Return whitelisted field names from a stored payload (best-effort)."""
        if not isinstance(raw_fields, dict):
            return []
        return [
            field
            for field in raw_fields.keys()
            if field in LORE_SUGGESTION_WHITELIST_FIELDS
        ]
