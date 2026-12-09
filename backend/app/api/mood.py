"""Mood HTTP routes: current decayed mood state (read-only)."""

from __future__ import annotations

from fastapi import APIRouter

from app.dependencies import MoodServiceDep
from app.models.character import DEFAULT_CHARACTER_ID
from app.schemas.mood import MoodState as MoodStateSchema
from app.schemas.mood import MoodStateResponse, MoodValues

router = APIRouter(prefix="/api", tags=["mood"])


@router.get("/mood", response_model=MoodStateResponse)
async def get_mood(mood_service: MoodServiceDep) -> MoodStateResponse:
    """Return the default character mood after time-based settling toward baseline."""
    state = await mood_service.read_state(DEFAULT_CHARACTER_ID)
    return MoodStateResponse(
        mood=MoodStateSchema(
            character_id=state.character_id,
            values=MoodValues(
                joy=state.joy,
                anger=state.anger,
                sadness=state.sadness,
                fear=state.fear,
                interest=state.interest,
                trust=state.trust,
            ),
            updated_at=state.updated_at,
        ),
    )
