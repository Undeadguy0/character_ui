"""Server-Sent Events helpers for chat reply streaming."""

from __future__ import annotations

import json
from typing import Any


def format_sse_event(event: str, data: dict[str, Any]) -> str:
    """Format a named SSE event with a JSON data payload.

    Returns a string suitable for FastAPI StreamingResponse
    (``text/event-stream``), ending with a blank line.
    """
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"event: {event}\ndata: {payload}\n\n"


def reply_started(*, message_id: str, reply_message_id: str) -> str:
    """SSE event emitted when reply generation begins."""
    return format_sse_event(
        "reply_started",
        {
            "message_id": message_id,
            "reply_message_id": reply_message_id,
        },
    )


def reply_chunk(
    *,
    message_id: str,
    reply_message_id: str,
    delta: str,
) -> str:
    """SSE event with an incremental reply text chunk."""
    return format_sse_event(
        "reply_chunk",
        {
            "message_id": message_id,
            "reply_message_id": reply_message_id,
            "delta": delta,
        },
    )


def reply_completed(
    *,
    message_id: str,
    reply_message_id: str,
    content: str,
) -> str:
    """SSE event emitted when the full reply is ready."""
    return format_sse_event(
        "reply_completed",
        {
            "message_id": message_id,
            "reply_message_id": reply_message_id,
            "content": content,
        },
    )


def reply_failed(
    *,
    message_id: str,
    reply_message_id: str,
    error_code: str,
    error_message: str,
) -> str:
    """SSE event emitted when reply generation fails."""
    return format_sse_event(
        "reply_failed",
        {
            "message_id": message_id,
            "reply_message_id": reply_message_id,
            "error": {
                "code": error_code,
                "message": error_message,
            },
        },
    )


def evaluation_unavailable(
    *,
    message: str,
    reason_code: str | None = None,
) -> str:
    """SSE informational event when emotional assessment is unavailable.

    Does not abort the reply stream. ``message`` must be user-safe Russian
    text with no secrets or raw provider errors (DECISIONS #5 / FR-011).
    """
    return format_sse_event(
        "evaluation_unavailable",
        {
            "message": message,
            "reason_code": reason_code,
        },
    )
