"""Feature 001 regression guard (Feature 002 polish / T048).

Ensures the Feature 001 chat integration modules stay importable and expose
their critical scenarios. Full green coverage is verified by running:

    uv run pytest tests/integration/test_chat_persist_before_llm.py \\
                  tests/integration/test_chat_sse.py -q
"""

from __future__ import annotations

import inspect


def test_feature001_modules_importable() -> None:
    """Feature 001 persist-before-LLM and SSE modules must remain importable."""
    import tests.integration.test_chat_persist_before_llm as persist_mod
    import tests.integration.test_chat_sse as sse_mod

    assert inspect.ismodule(persist_mod)
    assert inspect.ismodule(sse_mod)


def test_feature001_critical_scenarios_still_defined() -> None:
    """Critical Feature 001 test callables must remain defined unchanged by name."""
    import tests.integration.test_chat_persist_before_llm as persist_mod
    import tests.integration.test_chat_sse as sse_mod

    persist_names = (
        "test_user_message_committed_before_llm_call",
        "test_llm_failure_still_leaves_user_message_in_history",
    )
    sse_names = (
        "test_send_message_and_sse_reply_happy_path",
        "test_failed_stream_emits_reply_failed_and_hides_partial",
        "test_retry_same_message_no_duplicate_user_message",
    )

    for name in persist_names:
        fn = getattr(persist_mod, name, None)
        assert callable(fn), f"missing Feature 001 persist scenario: {name}"

    for name in sse_names:
        fn = getattr(sse_mod, name, None)
        assert callable(fn), f"missing Feature 001 SSE scenario: {name}"
