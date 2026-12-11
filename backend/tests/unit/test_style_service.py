"""Unit tests for style adaptation rules (feature 005 / T017).

Covers:
- corridor clamp `min <= current <= max`
- no B_i mutation
- bounded s_i/h_i overlay adjustments only
- explicit-request mapping for Russian phrases
- no-op when at corridor limit
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import pytest
from app.models.character import DEFAULT_CHARACTER_ID, CharacterProfile
from app.models.message import (
    DEFAULT_CONVERSATION_ID,
    Message,
    MessageRole,
    MessageStatus,
)
from app.models.style import StyleProfile
from app.services.style_service import StyleService
from sqlalchemy.ext.asyncio import AsyncSession


def make_profile(
    *,
    character_id: str = DEFAULT_CHARACTER_ID,
    name: str = "Мира",
    system_prompt: str = "Ты Мира из Калининграда. Тёплая и любопытная.",
) -> CharacterProfile:
    """Create a character profile with deterministic baseline/sensitivity/half-life."""
    return CharacterProfile(
        id=character_id,
        name=name,
        system_prompt=system_prompt,
        baseline_joy=0.5,
        baseline_anger=0.1,
        baseline_sadness=0.2,
        baseline_fear=0.1,
        baseline_interest=0.6,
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


def make_style_profile(
    *,
    character_id: str = DEFAULT_CHARACTER_ID,
    initiative: float = 50.0,
    verbosity: float = 50.0,
    formality: float = 30.0,
    humor: float = 50.0,
    topic_focus: float = 50.0,
) -> StyleProfile:
    """Create a style profile with explicit corridors for rule tests."""
    return StyleProfile(
        character_id=character_id,
        initiative=initiative,
        initiative_min=20.0,
        initiative_max=90.0,
        verbosity=verbosity,
        verbosity_min=20.0,
        verbosity_max=90.0,
        formality=formality,
        formality_min=10.0,
        formality_max=80.0,
        humor=humor,
        humor_min=10.0,
        humor_max=90.0,
        topic_focus=topic_focus,
        topic_focus_min=20.0,
        topic_focus_max=90.0,
        sensitivity_overrides={},
        half_life_overrides={},
        sensitivity_min_max={
            "joy": {"min": 0.2, "max": 2.0},
            "anger": {"min": 0.2, "max": 2.0},
            "sadness": {"min": 0.2, "max": 2.0},
            "fear": {"min": 0.2, "max": 2.0},
            "interest": {"min": 0.2, "max": 2.0},
            "trust": {"min": 0.2, "max": 2.0},
        },
        half_life_min_max={
            "joy": {"min": 1.0, "max": 168.0},
            "anger": {"min": 1.0, "max": 168.0},
            "sadness": {"min": 1.0, "max": 168.0},
            "fear": {"min": 1.0, "max": 168.0},
            "interest": {"min": 1.0, "max": 168.0},
            "trust": {"min": 1.0, "max": 168.0},
        },
    )


def make_character_message(
    *,
    conversation_id: str = DEFAULT_CONVERSATION_ID,
    content: str = "Привет! Как твой день?",
    message_id: str | None = None,
) -> Message:
    """Create a completed character message for feedback tests."""
    msg = Message(
        conversation_id=conversation_id,
        role=MessageRole.CHARACTER,
        content=content,
        status=MessageStatus.COMPLETED,
    )
    if message_id is not None:
        msg.id = message_id
    return msg


def _change_items(result: Any) -> list[Mapping[str, Any]]:
    """Normalize applied_changes into dict-like items for assertions."""
    changes = getattr(result, "applied_changes", None)
    if changes is None and isinstance(result, Mapping):
        changes = result.get("applied_changes", [])
    items: list[Mapping[str, Any]] = []
    for change in changes or []:
        if isinstance(change, Mapping):
            items.append(change)
        else:
            items.append(
                {
                    "parameter": getattr(change, "parameter", None),
                    "old_value": getattr(change, "old_value", None),
                    "new_value": getattr(change, "new_value", None),
                    "applied": getattr(change, "applied", None),
                    "reason": getattr(change, "reason", None),
                }
            )
    return items


def _find_change(result: Any, parameter: str) -> Mapping[str, Any] | None:
    for item in _change_items(result):
        if item.get("parameter") == parameter:
            return item
    return None


async def _seed_character_and_profile(
    db_session: AsyncSession,
    *,
    style_profile: StyleProfile | None = None,
) -> tuple[CharacterProfile, StyleProfile]:
    profile = make_profile()
    style = style_profile or make_style_profile(character_id=profile.id)
    db_session.add(profile)
    db_session.add(style)
    await db_session.commit()
    await db_session.refresh(profile)
    await db_session.refresh(style)
    return profile, style


class TestStyleCorridorClamp:
    """Style values must stay inside configured corridors."""

    @pytest.mark.asyncio
    async def test_explicit_request_clamps_to_corridor_bounds(
        self, db_session: AsyncSession
    ) -> None:
        await _seed_character_and_profile(
            db_session,
            style_profile=make_style_profile(verbosity=85.0),
        )
        service = StyleService(session=db_session)

        # Repeated "shorter" requests should never cross the min corridor.
        for _ in range(20):
            result = await service.apply_explicit_request(
                character_id=DEFAULT_CHARACTER_ID,
                text="Отвечай короче",
            )

        profile = await service.get_or_create_profile(DEFAULT_CHARACTER_ID)
        assert profile.verbosity_min <= profile.verbosity <= profile.verbosity_max
        assert profile.verbosity == pytest.approx(profile.verbosity_min)
        change = _find_change(result, "verbosity")
        # Last request at limit should be a no-op / clamped result.
        assert change is None or change.get("new_value") == change.get("old_value")

    @pytest.mark.asyncio
    async def test_feedback_clamps_to_corridor_bounds(
        self, db_session: AsyncSession
    ) -> None:
        character, _ = await _seed_character_and_profile(
            db_session,
            style_profile=make_style_profile(humor=88.0),
        )
        message = make_character_message()
        db_session.add(message)
        await db_session.commit()
        await db_session.refresh(message)

        service = StyleService(session=db_session)
        # Positive feedback can increase style aspects; force many attempts.
        for idx in range(20):
            await service.apply_feedback(
                character_id=character.id,
                message_id=message.id,
                value="up",
            )
            # ensure distinct events if implementation dedupes by idempotency key
            message.content = f"Ответ {idx}"
            await db_session.commit()

        profile = await service.get_or_create_profile(character.id)
        for name in ("initiative", "verbosity", "formality", "humor", "topic_focus"):
            value = float(getattr(profile, name))
            min_value = float(getattr(profile, f"{name}_min"))
            max_value = float(getattr(profile, f"{name}_max"))
            assert min_value <= value <= max_value


class TestStyleNoOpAtLimit:
    """Requests at corridor limits must not mutate values out of range."""

    @pytest.mark.asyncio
    async def test_explicit_request_at_min_limit_is_noop(
        self, db_session: AsyncSession
    ) -> None:
        _, style = await _seed_character_and_profile(
            db_session,
            style_profile=make_style_profile(verbosity=20.0),  # already at min
        )
        service = StyleService(session=db_session)

        result = await service.apply_explicit_request(
            character_id=DEFAULT_CHARACTER_ID,
            text="короче",
        )

        refreshed = await service.get_or_create_profile(DEFAULT_CHARACTER_ID)
        assert refreshed.verbosity == pytest.approx(style.verbosity_min)
        change = _find_change(result, "verbosity")
        assert change is None or change.get("applied") is False
        if change is not None:
            assert change.get("old_value") == change.get("new_value")

    @pytest.mark.asyncio
    async def test_explicit_request_at_max_limit_is_noop(
        self, db_session: AsyncSession
    ) -> None:
        await _seed_character_and_profile(
            db_session,
            style_profile=make_style_profile(formality=80.0),  # already at max
        )
        service = StyleService(session=db_session)

        result = await service.apply_explicit_request(
            character_id=DEFAULT_CHARACTER_ID,
            text="Пожалуйста, отвечай более формально",
        )

        refreshed = await service.get_or_create_profile(DEFAULT_CHARACTER_ID)
        assert refreshed.formality == pytest.approx(refreshed.formality_max)
        change = _find_change(result, "formality")
        assert change is None or change.get("applied") is False
        if change is not None:
            assert change.get("old_value") == change.get("new_value")


class TestExplicitRequestMapping:
    """Russian explicit requests must map to supported style parameters."""

    @pytest.mark.asyncio
    async def test_koroche_lowers_verbosity(self, db_session: AsyncSession) -> None:
        await _seed_character_and_profile(
            db_session, style_profile=make_style_profile(verbosity=60.0)
        )
        service = StyleService(session=db_session)

        result = await service.apply_explicit_request(
            character_id=DEFAULT_CHARACTER_ID,
            text="Пожалуйста, отвечай короче.",
        )

        profile = await service.get_or_create_profile(DEFAULT_CHARACTER_ID)
        assert profile.verbosity < 60.0
        change = _find_change(result, "verbosity")
        assert change is not None
        assert change.get("applied") is True
        assert float(change.get("new_value")) == pytest.approx(profile.verbosity)

    @pytest.mark.asyncio
    async def test_more_formal_raises_formality(self, db_session: AsyncSession) -> None:
        await _seed_character_and_profile(
            db_session, style_profile=make_style_profile(formality=30.0)
        )
        service = StyleService(session=db_session)

        result = await service.apply_explicit_request(
            character_id=DEFAULT_CHARACTER_ID,
            text="Будь более формально, пожалуйста.",
        )

        profile = await service.get_or_create_profile(DEFAULT_CHARACTER_ID)
        assert profile.formality > 30.0
        assert _find_change(result, "formality") is not None

    @pytest.mark.asyncio
    async def test_without_jokes_lowers_humor(self, db_session: AsyncSession) -> None:
        await _seed_character_and_profile(
            db_session, style_profile=make_style_profile(humor=60.0)
        )
        service = StyleService(session=db_session)

        result = await service.apply_explicit_request(
            character_id=DEFAULT_CHARACTER_ID,
            text="Без шуток, пожалуйста.",
        )

        profile = await service.get_or_create_profile(DEFAULT_CHARACTER_ID)
        assert profile.humor < 60.0
        assert _find_change(result, "humor") is not None

    @pytest.mark.asyncio
    async def test_more_initiative_raises_initiative(
        self, db_session: AsyncSession
    ) -> None:
        await _seed_character_and_profile(
            db_session, style_profile=make_style_profile(initiative=40.0)
        )
        service = StyleService(session=db_session)

        result = await service.apply_explicit_request(
            character_id=DEFAULT_CHARACTER_ID,
            text="Проявляй больше инициативы в разговоре.",
        )

        profile = await service.get_or_create_profile(DEFAULT_CHARACTER_ID)
        assert profile.initiative > 40.0
        assert _find_change(result, "initiative") is not None

    @pytest.mark.asyncio
    async def test_more_topic_focus_raises_topic_focus(
        self, db_session: AsyncSession
    ) -> None:
        await _seed_character_and_profile(
            db_session, style_profile=make_style_profile(topic_focus=40.0)
        )
        service = StyleService(session=db_session)

        result = await service.apply_explicit_request(
            character_id=DEFAULT_CHARACTER_ID,
            text="Чаще поднимай важные темы и держи фокус на теме.",
        )

        profile = await service.get_or_create_profile(DEFAULT_CHARACTER_ID)
        assert profile.topic_focus > 40.0
        assert _find_change(result, "topic_focus") is not None

    @pytest.mark.asyncio
    async def test_unknown_request_is_noop(self, db_session: AsyncSession) -> None:
        await _seed_character_and_profile(
            db_session,
            style_profile=make_style_profile(
                initiative=50.0,
                verbosity=50.0,
                formality=30.0,
                humor=50.0,
                topic_focus=50.0,
            ),
        )
        service = StyleService(session=db_session)

        result = await service.apply_explicit_request(
            character_id=DEFAULT_CHARACTER_ID,
            text="Расскажи анекдот про кота",
        )

        profile = await service.get_or_create_profile(DEFAULT_CHARACTER_ID)
        assert profile.initiative == pytest.approx(50.0)
        assert profile.verbosity == pytest.approx(50.0)
        assert profile.formality == pytest.approx(30.0)
        assert profile.humor == pytest.approx(50.0)
        assert profile.topic_focus == pytest.approx(50.0)
        assert _change_items(result) == []


class TestNoBaselineMutation:
    """Style adaptation must never mutate character baseline B_i values."""

    @pytest.mark.asyncio
    async def test_feedback_does_not_mutate_character_baselines(
        self, db_session: AsyncSession
    ) -> None:
        character, _ = await _seed_character_and_profile(db_session)
        message = make_character_message()
        db_session.add(message)
        await db_session.commit()
        await db_session.refresh(message)

        before = {
            "baseline_joy": character.baseline_joy,
            "baseline_anger": character.baseline_anger,
            "baseline_sadness": character.baseline_sadness,
            "baseline_fear": character.baseline_fear,
            "baseline_interest": character.baseline_interest,
            "baseline_trust": character.baseline_trust,
        }

        service = StyleService(session=db_session)
        await service.apply_feedback(
            character_id=character.id,
            message_id=message.id,
            value="down",
        )
        await db_session.refresh(character)

        after = {
            "baseline_joy": character.baseline_joy,
            "baseline_anger": character.baseline_anger,
            "baseline_sadness": character.baseline_sadness,
            "baseline_fear": character.baseline_fear,
            "baseline_interest": character.baseline_interest,
            "baseline_trust": character.baseline_trust,
        }
        assert after == before

    @pytest.mark.asyncio
    async def test_explicit_request_does_not_mutate_character_baselines(
        self, db_session: AsyncSession
    ) -> None:
        character, _ = await _seed_character_and_profile(db_session)
        before = {
            field: getattr(character, field)
            for field in (
                "baseline_joy",
                "baseline_anger",
                "baseline_sadness",
                "baseline_fear",
                "baseline_interest",
                "baseline_trust",
            )
        }

        service = StyleService(session=db_session)
        await service.apply_explicit_request(
            character_id=character.id,
            text="Будь более формально и короче, без шуток.",
        )
        await db_session.refresh(character)

        after = {field: getattr(character, field) for field in before}
        assert after == before


class TestEmotionOverlayBounds:
    """s_i/h_i overlays may change only within configured bounds."""

    def test_sensitivity_overrides_are_clamped_and_filtered(self) -> None:
        service = StyleService(session=object())  # type: ignore[arg-type]
        min_max = {
            "joy": {"min": 0.2, "max": 2.0},
            "anger": {"min": 0.2, "max": 2.0},
            "sadness": {"min": 0.2, "max": 2.0},
            "fear": {"min": 0.2, "max": 2.0},
            "interest": {"min": 0.2, "max": 2.0},
            "trust": {"min": 0.2, "max": 2.0},
        }
        overrides = {
            "joy": 99.0,  # above max
            "anger": 0.01,  # below min
            "trust": 1.5,  # within bounds
            "unknown": 1.0,  # not an allowed axis
        }

        if hasattr(service, "normalize_sensitivity_overrides"):
            normalized = service.normalize_sensitivity_overrides(overrides, min_max)
        elif hasattr(service, "clamp_sensitivity_overrides"):
            normalized = service.clamp_sensitivity_overrides(overrides, min_max)
        else:
            normalized = service._normalize_sensitivity_overrides(overrides, min_max)

        assert normalized["joy"] == pytest.approx(2.0)
        assert normalized["anger"] == pytest.approx(0.2)
        assert normalized["trust"] == pytest.approx(1.5)
        assert "unknown" not in normalized

    def test_half_life_overrides_are_clamped_and_filtered(self) -> None:
        service = StyleService(session=object())  # type: ignore[arg-type]
        min_max = {
            "joy": {"min": 1.0, "max": 168.0},
            "anger": {"min": 1.0, "max": 168.0},
            "sadness": {"min": 1.0, "max": 168.0},
            "fear": {"min": 1.0, "max": 168.0},
            "interest": {"min": 1.0, "max": 168.0},
            "trust": {"min": 1.0, "max": 168.0},
        }
        overrides = {
            "joy": 999.0,  # above max
            "sadness": 0.1,  # below min
            "interest": 48.0,  # within bounds
            "mood": 12.0,  # not an allowed axis
        }

        if hasattr(service, "normalize_half_life_overrides"):
            normalized = service.normalize_half_life_overrides(overrides, min_max)
        elif hasattr(service, "clamp_half_life_overrides"):
            normalized = service.clamp_half_life_overrides(overrides, min_max)
        else:
            normalized = service._normalize_half_life_overrides(overrides, min_max)

        assert normalized["joy"] == pytest.approx(168.0)
        assert normalized["sadness"] == pytest.approx(1.0)
        assert normalized["interest"] == pytest.approx(48.0)
        assert "mood" not in normalized

    @pytest.mark.asyncio
    async def test_profile_overlay_updates_do_not_touch_baselines(
        self, db_session: AsyncSession
    ) -> None:
        """Applying bounded s_i/h_i overlays must not mutate B_i baselines."""
        character, style = await _seed_character_and_profile(db_session)
        service = StyleService(session=db_session)
        before = {
            field: getattr(character, field)
            for field in (
                "baseline_joy",
                "baseline_anger",
                "baseline_sadness",
                "baseline_fear",
                "baseline_interest",
                "baseline_trust",
            )
        }

        # If service exposes an explicit overlay update method, use it.
        if hasattr(service, "apply_emotion_overrides"):
            await service.apply_emotion_overrides(
                character_id=character.id,
                sensitivity_overrides={"joy": 9.0, "anger": 0.0},
                half_life_overrides={"joy": 999.0, "anger": 0.0},
            )
        elif hasattr(service, "update_emotion_overrides"):
            await service.update_emotion_overrides(
                character_id=character.id,
                sensitivity_overrides={"joy": 9.0, "anger": 0.0},
                half_life_overrides={"joy": 999.0, "anger": 0.0},
            )
        else:
            # Fallback: exercise normalization helpers and ensure profile stays bounded.
            profile = await service.get_or_create_profile(character.id)
            min_max_s = profile.sensitivity_min_max or style.sensitivity_min_max or {}
            min_max_h = profile.half_life_min_max or style.half_life_min_max or {}
            if hasattr(service, "normalize_sensitivity_overrides"):
                s_norm = service.normalize_sensitivity_overrides(
                    {"joy": 9.0, "anger": 0.0}, min_max_s
                )
                h_norm = service.normalize_half_life_overrides(
                    {"joy": 999.0, "anger": 0.0}, min_max_h
                )
            elif hasattr(service, "clamp_sensitivity_overrides"):
                s_norm = service.clamp_sensitivity_overrides(
                    {"joy": 9.0, "anger": 0.0}, min_max_s
                )
                h_norm = service.clamp_half_life_overrides(
                    {"joy": 999.0, "anger": 0.0}, min_max_h
                )
            else:
                pytest.skip(
                    "StyleService has no overlay adjustment API yet; "
                    "T020 should implement bounded s_i/h_i overlay handling."
                )

            # When only normalization helpers exist, validate bounds directly.
            assert 0.2 <= float(s_norm["joy"]) <= 2.0
            assert 0.2 <= float(s_norm["anger"]) <= 2.0
            assert 1.0 <= float(h_norm["joy"]) <= 168.0
            assert 1.0 <= float(h_norm["anger"]) <= 168.0

        await db_session.refresh(character)
        after = {field: getattr(character, field) for field in before}
        assert after == before
