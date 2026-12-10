"""Idempotent default character profile and mood seed for app startup.

The default persona text is seeded from the bundled ``character_system.txt``
file only when creating the initial ``CharacterProfile``. Runtime reply flow
must read persona from ``CharacterProfile.system_prompt`` (canonical source).
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.db import async_session_factory
from app.emotions.types import (
    DEFAULT_BASELINE,
    DEFAULT_HALF_LIFE_HOURS,
    DEFAULT_SENSITIVITY,
    EmotionAxis,
)
from app.llm.prompts import load_character_system_prompt
from app.models.character import DEFAULT_CHARACTER_ID, CharacterProfile
from app.models.mood import MoodState

logger = logging.getLogger(__name__)

# Design-fill name from mockups; final persona is an open product question.
DEFAULT_CHARACTER_NAME = "Мира"


def _build_default_profile(*, now: datetime) -> CharacterProfile:
    """Build the default ``CharacterProfile`` seeded from the default prompt text."""
    system_prompt = load_character_system_prompt()
    return CharacterProfile(
        id=DEFAULT_CHARACTER_ID,
        name=DEFAULT_CHARACTER_NAME,
        system_prompt=system_prompt,
        baseline_joy=DEFAULT_BASELINE,
        baseline_anger=DEFAULT_BASELINE,
        baseline_sadness=DEFAULT_BASELINE,
        baseline_fear=DEFAULT_BASELINE,
        baseline_interest=DEFAULT_BASELINE,
        baseline_trust=DEFAULT_BASELINE,
        sensitivity_joy=DEFAULT_SENSITIVITY,
        sensitivity_anger=DEFAULT_SENSITIVITY,
        sensitivity_sadness=DEFAULT_SENSITIVITY,
        sensitivity_fear=DEFAULT_SENSITIVITY,
        sensitivity_interest=DEFAULT_SENSITIVITY,
        sensitivity_trust=DEFAULT_SENSITIVITY,
        decay_half_life_joy_hours=float(DEFAULT_HALF_LIFE_HOURS[EmotionAxis.JOY]),
        decay_half_life_anger_hours=float(DEFAULT_HALF_LIFE_HOURS[EmotionAxis.ANGER]),
        decay_half_life_sadness_hours=float(
            DEFAULT_HALF_LIFE_HOURS[EmotionAxis.SADNESS]
        ),
        decay_half_life_fear_hours=float(DEFAULT_HALF_LIFE_HOURS[EmotionAxis.FEAR]),
        decay_half_life_interest_hours=float(
            DEFAULT_HALF_LIFE_HOURS[EmotionAxis.INTEREST]
        ),
        decay_half_life_trust_hours=float(DEFAULT_HALF_LIFE_HOURS[EmotionAxis.TRUST]),
        created_at=now,
        updated_at=now,
    )


def _build_baseline_mood(
    profile: CharacterProfile,
    *,
    now: datetime,
) -> MoodState:
    """Initialize mood axes to the profile baselines."""
    return MoodState(
        character_id=profile.id,
        joy=float(profile.baseline_joy),
        anger=float(profile.baseline_anger),
        sadness=float(profile.baseline_sadness),
        fear=float(profile.baseline_fear),
        interest=float(profile.baseline_interest),
        trust=float(profile.baseline_trust),
        updated_at=now,
    )


async def ensure_default_character(
    session: AsyncSession | None = None,
    *,
    now: datetime | None = None,
) -> None:
    """Seed the default character profile and baseline mood if missing.

    Idempotent: existing profile and mood rows are left unchanged. When only
    mood is missing, it is created from the stored profile baselines.
    """
    moment = now if now is not None else datetime.now(UTC)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    else:
        moment = moment.astimezone(UTC)

    if session is not None:
        await _ensure_default_character(session, now=moment)
        return

    async with async_session_factory() as owned:
        await _ensure_default_character(owned, now=moment)


async def _ensure_default_character(session: AsyncSession, *, now: datetime) -> None:
    profile = await session.get(CharacterProfile, DEFAULT_CHARACTER_ID)
    created_profile = False
    if profile is None:
        profile = _build_default_profile(now=now)
        session.add(profile)
        created_profile = True
        logger.info(
            "Seeded default CharacterProfile id=%s from default persona seed text",
            DEFAULT_CHARACTER_ID,
        )

    mood = await session.get(MoodState, DEFAULT_CHARACTER_ID)
    created_mood = False
    if mood is None:
        # Flush so FK to character_profiles is visible if we just created it.
        if created_profile:
            await session.flush()
        mood = _build_baseline_mood(profile, now=now)
        session.add(mood)
        created_mood = True
        logger.info(
            "Seeded MoodState for character_id=%s from baselines",
            DEFAULT_CHARACTER_ID,
        )

    if created_profile or created_mood:
        await session.commit()
    else:
        logger.debug(
            "Default character id=%s already present; bootstrap skipped",
            DEFAULT_CHARACTER_ID,
        )
