"""Explicit default-character seed helper.

The default persona text is seeded from the bundled ``character_system.txt``
file only when creating the initial ``CharacterProfile``. Runtime reply flow
must read persona from ``CharacterProfile.system_prompt`` (canonical source).

Runtime startup/request paths must NOT call this implicitly: a deleted default
character must not be silently recreated and a zero-characters state is valid.
This helper remains for explicit bootstrap contexts (fresh DB/tests/migration
compat) and only seeds when there are no characters yet.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy import func, select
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
    """Seed the default character only for an empty, fresh database.

    Idempotent and migration-safe:
    - If the default character exists, only missing mood is repaired.
    - If the default character is missing but other characters exist, do nothing
      (the default was deleted/replaced and must not be silently recreated).
    - If no characters exist at all, seed the initial default character.

    Runtime startup must not call this. Chat/request paths should not rely on it
    to recreate deleted defaults (T022 removes that dependency).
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
    if profile is not None:
        mood = await session.get(MoodState, DEFAULT_CHARACTER_ID)
        if mood is None:
            session.add(_build_baseline_mood(profile, now=now))
            await session.commit()
            logger.info(
                "Seeded missing MoodState for existing character_id=%s",
                DEFAULT_CHARACTER_ID,
            )
        else:
            logger.debug(
                "Default character id=%s already present; bootstrap skipped",
                DEFAULT_CHARACTER_ID,
            )
        return

    # Default is missing. Only seed on a truly fresh DB (no characters at all).
    # This prevents silent recreation when a user deleted/replaced the default.
    existing_characters = await session.scalar(
        select(func.count()).select_from(CharacterProfile)
    )
    if int(existing_characters or 0) > 0:
        logger.info(
            "Default character id=%s missing but other characters exist; "
            "skipping bootstrap (deleted default must not be recreated)",
            DEFAULT_CHARACTER_ID,
        )
        return

    profile = _build_default_profile(now=now)
    session.add(profile)
    await session.flush()
    session.add(_build_baseline_mood(profile, now=now))
    await session.commit()
    logger.info(
        "Seeded default CharacterProfile id=%s for fresh empty database",
        DEFAULT_CHARACTER_ID,
    )
