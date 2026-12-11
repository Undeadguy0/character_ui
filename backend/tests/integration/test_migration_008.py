"""Integration regression: Alembic 008 migrates pre-008 default data safely.

Covers the Feature 008 migration contract:
- pre-008 DB with default character + mood + messages + memory_fact/summary/story
  (conversation_id='default') -> after `alembic upgrade head` data is preserved
  (messages/profile/mood/facts/story still there), conversation row with
  id=`default` exists for character `default`, memory_facts/conversation_summaries/
  story_events no longer have conversation_id column.
- no deleted-default recreation: after migration, app startup/init bootstrap path
  must not recreate a deleted default character.
"""

from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path

from alembic import command
from alembic.config import Config
from app.config import get_settings
from sqlalchemy.ext.asyncio import create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[2]
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"


def _alembic_config(db_url: str) -> Config:
    """Build Alembic config pointed at a temp SQLite database."""
    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def _create_pre_008_schema(db_path: Path) -> None:
    """Create a minimal pre-008 schema and seed default data."""
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(
            """
            PRAGMA foreign_keys = OFF;

            CREATE TABLE character_profiles (
                id VARCHAR(64) NOT NULL PRIMARY KEY,
                name VARCHAR(128) NOT NULL,
                system_prompt TEXT NOT NULL,
                baseline_joy FLOAT NOT NULL,
                baseline_anger FLOAT NOT NULL,
                baseline_sadness FLOAT NOT NULL,
                baseline_fear FLOAT NOT NULL,
                baseline_interest FLOAT NOT NULL,
                baseline_trust FLOAT NOT NULL,
                sensitivity_joy FLOAT NOT NULL,
                sensitivity_anger FLOAT NOT NULL,
                sensitivity_sadness FLOAT NOT NULL,
                sensitivity_fear FLOAT NOT NULL,
                sensitivity_interest FLOAT NOT NULL,
                sensitivity_trust FLOAT NOT NULL,
                decay_half_life_joy_hours FLOAT NOT NULL,
                decay_half_life_anger_hours FLOAT NOT NULL,
                decay_half_life_sadness_hours FLOAT NOT NULL,
                decay_half_life_fear_hours FLOAT NOT NULL,
                decay_half_life_interest_hours FLOAT NOT NULL,
                decay_half_life_trust_hours FLOAT NOT NULL,
                created_at DATETIME NOT NULL,
                updated_at DATETIME NOT NULL
            );

            CREATE TABLE messages (
                id VARCHAR(36) NOT NULL PRIMARY KEY,
                conversation_id VARCHAR(64) NOT NULL,
                role VARCHAR(9) NOT NULL,
                content TEXT NOT NULL,
                status VARCHAR(9) NOT NULL,
                message_type VARCHAR(9) NOT NULL,
                reply_to_message_id VARCHAR(36),
                error_code VARCHAR(64),
                error_message TEXT,
                source_name VARCHAR(256),
                original_url TEXT,
                title TEXT,
                summary TEXT,
                is_fiction BOOLEAN,
                created_at DATETIME NOT NULL,
                updated_at DATETIME NOT NULL
            );
            CREATE INDEX ix_messages_conversation_id ON messages (conversation_id);
            CREATE INDEX ix_messages_conversation_created_at
                ON messages (conversation_id, created_at);

            CREATE TABLE mood_states (
                character_id VARCHAR(64) NOT NULL PRIMARY KEY,
                joy FLOAT NOT NULL,
                anger FLOAT NOT NULL,
                sadness FLOAT NOT NULL,
                fear FLOAT NOT NULL,
                interest FLOAT NOT NULL,
                trust FLOAT NOT NULL,
                updated_at DATETIME NOT NULL,
                FOREIGN KEY(character_id)
                    REFERENCES character_profiles(id) ON DELETE CASCADE
            );

            CREATE TABLE memory_facts (
                id VARCHAR(36) NOT NULL PRIMARY KEY,
                character_id VARCHAR(64) NOT NULL,
                conversation_id VARCHAR(64) NOT NULL,
                subject_type VARCHAR(9) NOT NULL,
                subject_name VARCHAR(256) NOT NULL,
                fact_key VARCHAR(256) NOT NULL,
                content TEXT NOT NULL,
                importance FLOAT NOT NULL,
                confidence FLOAT,
                source_message_id VARCHAR(36),
                is_active BOOLEAN NOT NULL,
                created_at DATETIME NOT NULL,
                updated_at DATETIME NOT NULL,
                last_seen_at DATETIME NOT NULL,
                FOREIGN KEY(character_id)
                    REFERENCES character_profiles(id) ON DELETE CASCADE,
                FOREIGN KEY(source_message_id)
                    REFERENCES messages(id) ON DELETE SET NULL,
                CONSTRAINT ck_memory_facts_importance_range
                    CHECK (importance >= 0.0 AND importance <= 1.0),
                CONSTRAINT ck_memory_facts_confidence_range
                    CHECK (
                        confidence IS NULL
                        OR (confidence >= 0.0 AND confidence <= 1.0)
                    )
            );
            CREATE INDEX ix_memory_facts_character_id
                ON memory_facts (character_id);
            CREATE INDEX ix_memory_facts_conversation_id
                ON memory_facts (conversation_id);
            CREATE UNIQUE INDEX uq_memory_facts_active_dedupe
                ON memory_facts (
                    character_id,
                    conversation_id,
                    subject_type,
                    subject_name,
                    fact_key
                )
                WHERE is_active = 1;

            CREATE TABLE conversation_summaries (
                id VARCHAR(36) NOT NULL PRIMARY KEY,
                character_id VARCHAR(64) NOT NULL,
                conversation_id VARCHAR(64) NOT NULL,
                summary_text TEXT NOT NULL,
                covered_until_message_id VARCHAR(36),
                covered_message_count INTEGER NOT NULL,
                created_at DATETIME NOT NULL,
                updated_at DATETIME NOT NULL,
                FOREIGN KEY(character_id)
                    REFERENCES character_profiles(id) ON DELETE CASCADE,
                FOREIGN KEY(covered_until_message_id)
                    REFERENCES messages(id) ON DELETE SET NULL,
                CONSTRAINT ck_conversation_summaries_covered_count_non_negative
                    CHECK (covered_message_count >= 0)
            );
            CREATE INDEX ix_conversation_summaries_character_id
                ON conversation_summaries (character_id);
            CREATE INDEX ix_conversation_summaries_conversation_id
                ON conversation_summaries (conversation_id);
            CREATE UNIQUE INDEX uq_conversation_summaries_character_conversation
                ON conversation_summaries (character_id, conversation_id);

            CREATE TABLE story_events (
                id VARCHAR(36) NOT NULL PRIMARY KEY,
                character_id VARCHAR(64) NOT NULL,
                conversation_id VARCHAR(64) NOT NULL,
                happened_at DATETIME NOT NULL,
                gap_start_at DATETIME NOT NULL,
                gap_end_at DATETIME NOT NULL,
                title VARCHAR(256) NOT NULL,
                content TEXT NOT NULL,
                is_fiction BOOLEAN NOT NULL DEFAULT 1,
                participants JSON,
                mood_effect_summary TEXT,
                contradiction_note TEXT,
                is_intimate BOOLEAN NOT NULL DEFAULT 0,
                source_kind VARCHAR(64) NOT NULL,
                created_at DATETIME NOT NULL,
                FOREIGN KEY(character_id)
                    REFERENCES character_profiles(id) ON DELETE CASCADE,
                CONSTRAINT ck_story_events_gap_order
                    CHECK (gap_end_at >= gap_start_at),
                CONSTRAINT ck_story_events_is_fiction_true CHECK (is_fiction = 1),
                CONSTRAINT ck_story_events_title_not_empty
                    CHECK (length(title) > 0),
                CONSTRAINT ck_story_events_content_not_empty
                    CHECK (length(content) > 0)
            );
            CREATE INDEX ix_story_events_character_id
                ON story_events (character_id);
            CREATE INDEX ix_story_events_conversation_id
                ON story_events (conversation_id);
            CREATE INDEX ix_story_events_happened_at ON story_events (happened_at);
            CREATE INDEX ix_story_events_character_happened_at
                ON story_events (character_id, happened_at);
            CREATE INDEX ix_story_events_character_created_at
                ON story_events (character_id, created_at);
            """
        )

        conn.execute(
            """
            INSERT INTO character_profiles (
                id, name, system_prompt,
                baseline_joy, baseline_anger, baseline_sadness,
                baseline_fear, baseline_interest, baseline_trust,
                sensitivity_joy, sensitivity_anger, sensitivity_sadness,
                sensitivity_fear, sensitivity_interest, sensitivity_trust,
                decay_half_life_joy_hours, decay_half_life_anger_hours,
                decay_half_life_sadness_hours, decay_half_life_fear_hours,
                decay_half_life_interest_hours, decay_half_life_trust_hours,
                created_at, updated_at
            ) VALUES (
                'default', 'Мира', 'Старый системный промпт',
                0.55, 0.15, 0.2, 0.15, 0.55, 0.55,
                1.0, 1.0, 1.0, 1.0, 1.0, 1.0,
                72.0, 48.0, 96.0, 48.0, 72.0, 120.0,
                '2026-01-01 10:00:00', '2026-01-01 10:00:00'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO mood_states (
                character_id, joy, anger, sadness, fear, interest, trust, updated_at
            ) VALUES (
                'default', 0.7, 0.1, 0.2, 0.1, 0.8, 0.6, '2026-01-02 12:00:00'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO messages (
                id, conversation_id, role, content, status, message_type,
                reply_to_message_id, error_code, error_message,
                source_name, original_url, title, summary, is_fiction,
                created_at, updated_at
            ) VALUES (
                'msg-user-1', 'default', 'user', 'Привет', 'completed', 'message',
                NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL,
                '2026-01-02 12:00:00', '2026-01-02 12:00:00'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO messages (
                id, conversation_id, role, content, status, message_type,
                reply_to_message_id, error_code, error_message,
                source_name, original_url, title, summary, is_fiction,
                created_at, updated_at
            ) VALUES (
                'msg-char-1', 'default', 'character', 'Привет! Как ты?',
                'completed', 'message',
                'msg-user-1', NULL, NULL, NULL, NULL, NULL, NULL, NULL,
                '2026-01-02 12:00:05', '2026-01-02 12:00:05'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO memory_facts (
                id, character_id, conversation_id, subject_type, subject_name,
                fact_key, content, importance, confidence, source_message_id,
                is_active, created_at, updated_at, last_seen_at
            ) VALUES (
                'fact-1', 'default', 'default', 'user', 'Алексей',
                'favorite_color', 'Любит синий цвет', 0.8, 0.95, 'msg-user-1',
                1, '2026-01-02 12:00:10', '2026-01-02 12:00:10', '2026-01-02 12:00:10'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO conversation_summaries (
                id, character_id, conversation_id, summary_text,
                covered_until_message_id, covered_message_count,
                created_at, updated_at
            ) VALUES (
                'summary-1', 'default', 'default', 'Пользователь поздоровался.',
                'msg-char-1', 2,
                '2026-01-02 12:05:00', '2026-01-02 12:05:00'
            )
            """
        )
        conn.execute(
            """
            INSERT INTO story_events (
                id, character_id, conversation_id, happened_at,
                gap_start_at, gap_end_at,
                title, content, is_fiction, participants, mood_effect_summary,
                contradiction_note, is_intimate, source_kind, created_at
            ) VALUES (
                'story-1', 'default', 'default',
                '2026-01-01 15:00:00', '2026-01-01 10:00:00', '2026-01-02 10:00:00',
                'Прогулка у моря', 'Вышла прогуляться к морю.', 1,
                '["знакомый"]', 'спокойствие', NULL, 0, 'generated_gap_event',
                '2026-01-02 12:06:00'
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def _table_columns(db_path: Path, table: str) -> set[str]:
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
        return {str(row[1]) for row in rows}
    finally:
        conn.close()


def _fetch_one(
    db_path: Path,
    query: str,
    params: tuple[object, ...] = (),
) -> tuple[object, ...] | None:
    conn = sqlite3.connect(db_path)
    try:
        row = conn.execute(query, params).fetchone()
        return tuple(row) if row is not None else None
    finally:
        conn.close()


def _fetch_all(
    db_path: Path,
    query: str,
    params: tuple[object, ...] = (),
) -> list[tuple[object, ...]]:
    conn = sqlite3.connect(db_path)
    try:
        return [tuple(row) for row in conn.execute(query, params).fetchall()]
    finally:
        conn.close()


def _run_alembic_upgrade_head(db_path: Path, monkeypatch) -> None:
    db_url = f"sqlite+aiosqlite:///{db_path}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()
    try:
        command.upgrade(_alembic_config(db_url), "head")
    finally:
        get_settings.cache_clear()


def _run_init_db_startup(db_path: Path, monkeypatch) -> None:
    """Run the real app startup init_db() against the temp DB."""
    import app.db as db_module

    db_url = f"sqlite+aiosqlite:///{db_path}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()
    test_engine = create_async_engine(db_url)
    monkeypatch.setattr(db_module, "engine", test_engine)

    async def _run() -> None:
        try:
            await db_module.init_db()
        finally:
            await test_engine.dispose()

    asyncio.run(_run())
    get_settings.cache_clear()


def test_migration_008_preserves_default_data_and_maps_default_conversation(
    tmp_path: Path,
    monkeypatch,
) -> None:
    """Pre-008 default data survives upgrade and default conversation is created."""
    db_path = tmp_path / "pre008.db"
    _create_pre_008_schema(db_path)

    _run_alembic_upgrade_head(db_path, monkeypatch)

    # Character profile preserved (and new columns exist as nullable).
    profile = _fetch_one(
        db_path,
        """
        SELECT id, name, system_prompt, backstory, lore, city, country
        FROM character_profiles
        WHERE id = 'default'
        """,
    )
    assert profile == (
        "default",
        "Мира",
        "Старый системный промпт",
        None,
        None,
        None,
        None,
    )

    # Mood preserved.
    mood = _fetch_one(
        db_path,
        """
        SELECT character_id, joy, anger, sadness, fear, interest, trust, updated_at
        FROM mood_states
        WHERE character_id = 'default'
        """,
    )
    assert mood == (
        "default",
        0.7,
        0.1,
        0.2,
        0.1,
        0.8,
        0.6,
        "2026-01-02 12:00:00",
    )

    # Messages preserved and still point to conversation_id='default'.
    messages = _fetch_all(
        db_path,
        """
        SELECT id, conversation_id, role, content, reply_to_message_id
        FROM messages
        ORDER BY created_at
        """,
    )
    assert messages == [
        ("msg-user-1", "default", "user", "Привет", None),
        ("msg-char-1", "default", "character", "Привет! Как ты?", "msg-user-1"),
    ]

    # Default conversation row created for the default character.
    conversation = _fetch_one(
        db_path,
        "SELECT id, character_id, title FROM conversations WHERE id = 'default'",
    )
    assert conversation is not None
    assert conversation[0] == "default"
    assert conversation[1] == "default"
    # title is set by migration ("Основной чат") for the default conversation.
    assert conversation[2] == "Основной чат"

    # Memory fact preserved; conversation scope column removed.
    fact = _fetch_one(
        db_path,
        """
        SELECT id, character_id, subject_type, subject_name, fact_key, content
        FROM memory_facts
        WHERE id = 'fact-1'
        """,
    )
    assert fact == (
        "fact-1",
        "default",
        "user",
        "Алексей",
        "favorite_color",
        "Любит синий цвет",
    )
    assert "conversation_id" not in _table_columns(db_path, "memory_facts")

    # Conversation summary preserved; conversation scope column removed.
    summary = _fetch_one(
        db_path,
        """
        SELECT id, character_id, summary_text, covered_message_count
        FROM conversation_summaries
        WHERE id = 'summary-1'
        """,
    )
    assert summary == (
        "summary-1",
        "default",
        "Пользователь поздоровался.",
        2,
    )
    assert "conversation_id" not in _table_columns(db_path, "conversation_summaries")

    # Story event preserved; conversation scope column removed.
    story = _fetch_one(
        db_path,
        """
        SELECT id, character_id, title, content, is_fiction
        FROM story_events
        WHERE id = 'story-1'
        """,
    )
    assert story == (
        "story-1",
        "default",
        "Прогулка у моря",
        "Вышла прогуляться к морю.",
        1,
    )
    assert "conversation_id" not in _table_columns(db_path, "story_events")


def test_migration_008_does_not_recreate_deleted_default_character(
    tmp_path: Path,
    monkeypatch,
) -> None:
    """After migration, runtime startup/bootstrap must not recreate deleted default."""
    db_path = tmp_path / "pre008_deleted_default.db"
    _create_pre_008_schema(db_path)
    _run_alembic_upgrade_head(db_path, monkeypatch)

    # Simulate user deleting the default character after migration.
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute("DELETE FROM conversations WHERE character_id = 'default'")
        conn.execute("DELETE FROM mood_states WHERE character_id = 'default'")
        conn.execute("DELETE FROM memory_facts WHERE character_id = 'default'")
        conn.execute(
            "DELETE FROM conversation_summaries WHERE character_id = 'default'"
        )
        conn.execute("DELETE FROM story_events WHERE character_id = 'default'")
        conn.execute("DELETE FROM messages WHERE conversation_id = 'default'")
        conn.execute("DELETE FROM character_profiles WHERE id = 'default'")
        conn.commit()
    finally:
        conn.close()

    assert (
        _fetch_one(
            db_path,
            "SELECT id FROM character_profiles WHERE id = 'default'",
        )
        is None
    )

    # Actual app startup bootstrap path: init_db() (lifespan). Must not recreate.
    _run_init_db_startup(db_path, monkeypatch)

    assert (
        _fetch_one(
            db_path,
            "SELECT id FROM character_profiles WHERE id = 'default'",
        )
        is None
    )
    assert _fetch_one(db_path, "SELECT COUNT(*) FROM character_profiles") == (0,)
