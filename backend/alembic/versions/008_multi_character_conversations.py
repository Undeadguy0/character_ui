"""Add multi-character conversations and persona/lore schema for Feature 008.

Revision ID: 008_multi_character_conversations
Revises:
Create Date: 2026-12-11
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "008_multi_character_conversations"
down_revision = None
branch_labels = None
depends_on = None


class _Schema:
    """Schema introspection helper that degrades gracefully in offline mode.

    In offline/--sql mode we cannot inspect the target DB. We assume a pre-008
    schema (base tables exist, new Feature 008 tables/columns do not yet exist,
    legacy conversation_id columns exist where the ORM no longer has them).
    This keeps `alembic upgrade head --sql` usable as a smoke check.
    """

    PRE_008_TABLES = {
        "character_profiles",
        "messages",
        "memory_facts",
        "conversation_summaries",
        "story_events",
        "mood_states",
        "emotion_log",
        "news_sources",
        "news_items",
        "style_profiles",
        "style_change_events",
        "app_settings",
    }
    PRE_008_COLUMNS = {
        "messages": {"conversation_id"},
        "memory_facts": {"conversation_id"},
        "conversation_summaries": {"conversation_id"},
        "story_events": {"conversation_id"},
    }

    def __init__(self, bind: sa.engine.Connection) -> None:
        self.offline = False
        self._inspector: sa.Inspector | None = None
        try:
            from alembic import context as alembic_context

            self.offline = bool(alembic_context.is_offline_mode())
        except Exception:
            self.offline = False
        if not self.offline:
            try:
                self._inspector = sa.inspect(bind)
            except Exception:
                self.offline = True

    def refresh(self) -> None:
        """Clear inspector cache after DDL so subsequent checks see new objects."""
        if self._inspector is not None:
            self._inspector.clear_cache()

    def has_table(self, name: str) -> bool:
        if self._inspector is None:
            return name in self.PRE_008_TABLES
        self._inspector.clear_cache()
        return name in self._inspector.get_table_names()

    def has_column(self, table: str, column: str) -> bool:
        if self._inspector is None:
            return column in self.PRE_008_COLUMNS.get(table, set())
        if not self.has_table(table):
            return False
        self._inspector.clear_cache()
        return any(col["name"] == column for col in self._inspector.get_columns(table))

    def index_names(self, table: str) -> set[str]:
        if self._inspector is None:
            # Conservative: assume legacy indexes may exist.
            return set()
        if not self.has_table(table):
            return set()
        self._inspector.clear_cache()
        return {idx["name"] for idx in self._inspector.get_indexes(table)}


def upgrade() -> None:
    bind = op.get_bind()
    schema = _Schema(bind)

    # Fresh/empty DB: there is no pre-008 schema to migrate. Return early so we do
    # not create a partial schema (only new tables) and stamp head on an empty DB.
    # The app's init_db()/create_all() will create the full current schema, and
    # Alembic being at head is harmless (T007 reconciles startup/migrations).
    if not schema.offline:
        existing_tables = set(sa.inspect(bind).get_table_names())
        if (
            "character_profiles" not in existing_tables
            and "messages" not in existing_tables
        ):
            print(
                "008 migration: fresh DB detected (no pre-008 base tables); skipping."
            )
            return

    # 1) Extend character_profiles with persona/location fields.
    if schema.has_table("character_profiles"):
        with op.batch_alter_table("character_profiles") as batch_op:
            if not schema.has_column("character_profiles", "backstory"):
                batch_op.add_column(sa.Column("backstory", sa.Text(), nullable=True))
            if not schema.has_column("character_profiles", "lore"):
                batch_op.add_column(sa.Column("lore", sa.Text(), nullable=True))
            if not schema.has_column("character_profiles", "city"):
                batch_op.add_column(
                    sa.Column("city", sa.String(length=128), nullable=True)
                )
            if not schema.has_column("character_profiles", "country"):
                batch_op.add_column(
                    sa.Column("country", sa.String(length=128), nullable=True)
                )

    # 2) Create conversations table.
    if not schema.has_table("conversations"):
        op.create_table(
            "conversations",
            sa.Column("id", sa.String(length=64), primary_key=True, nullable=False),
            sa.Column("character_id", sa.String(length=64), nullable=False),
            sa.Column("title", sa.String(length=256), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(
                ["character_id"],
                ["character_profiles.id"],
                name="fk_conversations_character_id_character_profiles",
            ),
        )
        op.create_index(
            "ix_conversations_character_id",
            "conversations",
            ["character_id"],
            unique=False,
        )

    # 3) Create character_friends table.
    if not schema.has_table("character_friends"):
        op.create_table(
            "character_friends",
            sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
            sa.Column("character_id", sa.String(length=64), nullable=False),
            sa.Column("name", sa.String(length=128), nullable=False),
            sa.Column("relationship", sa.String(length=128), nullable=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(
                ["character_id"],
                ["character_profiles.id"],
                name="fk_character_friends_character_id_character_profiles",
            ),
        )
        op.create_index(
            "ix_character_friends_character_id",
            "character_friends",
            ["character_id"],
            unique=False,
        )

    # 4) Create lore_suggestions table.
    if not schema.has_table("lore_suggestions"):
        op.create_table(
            "lore_suggestions",
            sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
            sa.Column("character_id", sa.String(length=64), nullable=False),
            sa.Column("source_message_id", sa.String(length=36), nullable=True),
            sa.Column("proposed_fields", sa.JSON(), nullable=False),
            sa.Column("current_fields", sa.JSON(), nullable=True),
            sa.Column("reason", sa.Text(), nullable=True),
            sa.Column("status", sa.String(length=16), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("applied_by", sa.String(length=32), nullable=True),
            sa.ForeignKeyConstraint(
                ["character_id"],
                ["character_profiles.id"],
                name="fk_lore_suggestions_character_id_character_profiles",
            ),
            sa.ForeignKeyConstraint(
                ["source_message_id"],
                ["messages.id"],
                name="fk_lore_suggestions_source_message_id_messages",
            ),
        )
        op.create_index(
            "ix_lore_suggestions_character_id",
            "lore_suggestions",
            ["character_id"],
            unique=False,
        )
        op.create_index(
            "ix_lore_suggestions_character_status_created_at",
            "lore_suggestions",
            ["character_id", "status", "created_at"],
            unique=False,
        )

    # 5) Data migration: preserve default conversation mapping.
    # Pure SQL (no Python-side reads) so this works in offline --sql mode too.
    if schema.has_table("character_profiles") and schema.has_table("conversations"):
        # Data-preserving path only: if messages reference default conversation but
        # no default character exists, create a minimal default profile so the
        # migrated conversation/messages remain FK-consistent. Migration-only; runtime
        # must not recreate deleted defaults.
        if schema.has_table("messages") and schema.has_column(
            "messages", "conversation_id"
        ):
            op.execute(
                sa.text(
                    """
                    INSERT INTO character_profiles (
                        id, name, system_prompt, backstory, lore, city, country,
                        baseline_joy, baseline_anger, baseline_sadness, baseline_fear,
                        baseline_interest, baseline_trust,
                        sensitivity_joy, sensitivity_anger, sensitivity_sadness,
                        sensitivity_fear, sensitivity_interest, sensitivity_trust,
                        decay_half_life_joy_hours, decay_half_life_anger_hours,
                        decay_half_life_sadness_hours, decay_half_life_fear_hours,
                        decay_half_life_interest_hours, decay_half_life_trust_hours,
                        created_at, updated_at
                    )
                    SELECT
                        'default', 'Мигрированный персонаж', '', NULL, NULL, NULL, NULL,
                        50.0, 15.0, 20.0, 15.0, 55.0, 55.0,
                        1.0, 1.0, 1.0, 1.0, 1.0, 1.0,
                        72.0, 48.0, 96.0, 48.0, 72.0, 120.0,
                        CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
                    WHERE EXISTS (
                        SELECT 1 FROM messages WHERE conversation_id = 'default'
                    )
                    AND NOT EXISTS (
                        SELECT 1 FROM character_profiles WHERE id = 'default'
                    )
                    """
                )
            )

        # Ensure default conversation exists when default character exists.
        op.execute(
            sa.text(
                """
                INSERT INTO conversations (
                    id, character_id, title, created_at, updated_at
                )
                SELECT
                    'default',
                    'default',
                    'Основной чат',
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP
                WHERE EXISTS (
                    SELECT 1 FROM character_profiles WHERE id = 'default'
                )
                AND NOT EXISTS (
                    SELECT 1 FROM conversations WHERE id = 'default'
                )
                """
            )
        )

        # Defensive: preserve any non-default conversation IDs referenced by
        # pre-008 messages by attaching them to the default character when present.
        if schema.has_table("messages") and schema.has_column(
            "messages", "conversation_id"
        ):
            op.execute(
                sa.text(
                    """
                    INSERT INTO conversations (
                        id, character_id, title, created_at, updated_at
                    )
                    SELECT DISTINCT
                        m.conversation_id,
                        'default',
                        NULL,
                        CURRENT_TIMESTAMP,
                        CURRENT_TIMESTAMP
                    FROM messages m
                    LEFT JOIN conversations c ON c.id = m.conversation_id
                    WHERE c.id IS NULL
                      AND m.conversation_id IS NOT NULL
                      AND EXISTS (
                          SELECT 1 FROM character_profiles WHERE id = 'default'
                      )
                    """
                )
            )

    if schema.offline:
        # SQLite batch table rebuilds require live reflection; offline --sql cannot
        # safely emit them without copy_from table definitions. The real migration
        # path is online `alembic upgrade head` against a pre-008 DB.
        print(
            "008 migration: offline --sql mode skips batch table rebuilds "
            "(messages/memory_facts/conversation_summaries/story_events). "
            "Run `alembic upgrade head` online against a pre-008 database."
        )
        return

    # 6) Rebuild messages to enforce FK conversation_id -> conversations.id.
    # Batch recreate copies existing columns/indexes; we only add the FK.
    if schema.has_table("messages"):
        with op.batch_alter_table("messages", recreate="always") as batch_op:
            batch_op.create_foreign_key(
                "fk_messages_conversation_id_conversations",
                "conversations",
                ["conversation_id"],
                ["id"],
                ondelete="CASCADE",
            )

    # 7) Rebuild memory_facts for character-scope uniqueness and no conversation_id.
    if schema.has_table("memory_facts"):
        has_conv_id = schema.has_column("memory_facts", "conversation_id")
        if has_conv_id:
            # Collapse duplicates that would violate the new active unique index.
            op.execute(
                sa.text(
                    """
                    DELETE FROM memory_facts
                    WHERE is_active = 1
                      AND id NOT IN (
                        SELECT id FROM (
                          SELECT id,
                                 ROW_NUMBER() OVER (
                                   PARTITION BY
                                     character_id,
                                     subject_type,
                                     subject_name,
                                     fact_key
                                   ORDER BY
                                     COALESCE(
                                       last_seen_at, updated_at, created_at
                                     ) DESC,
                                     COALESCE(updated_at, created_at) DESC,
                                     id DESC
                                 ) AS rn
                          FROM memory_facts
                          WHERE is_active = 1
                        ) ranked
                        WHERE ranked.rn = 1
                      )
                    """
                )
            )
        with op.batch_alter_table("memory_facts", recreate="always") as batch_op:
            old_indexes = schema.index_names("memory_facts")
            # Drop old index definition (pre-008 included conversation_id).
            if schema.offline or "uq_memory_facts_active_dedupe" in old_indexes:
                batch_op.drop_index("uq_memory_facts_active_dedupe")
            if has_conv_id:
                if schema.offline or "ix_memory_facts_conversation_id" in old_indexes:
                    batch_op.drop_index("ix_memory_facts_conversation_id")
                batch_op.drop_column("conversation_id")
            # Recreate the active unique index with character scope.
            batch_op.create_index(
                "uq_memory_facts_active_dedupe",
                ["character_id", "subject_type", "subject_name", "fact_key"],
                unique=True,
                sqlite_where=sa.text("is_active = 1"),
            )

    # 8) Rebuild conversation_summaries for character-scope uniqueness.
    if schema.has_table("conversation_summaries"):
        has_conv_id = schema.has_column("conversation_summaries", "conversation_id")
        if has_conv_id:
            op.execute(
                sa.text(
                    """
                    DELETE FROM conversation_summaries
                    WHERE id NOT IN (
                      SELECT id FROM (
                        SELECT id,
                               ROW_NUMBER() OVER (
                                 PARTITION BY character_id
                                 ORDER BY
                                   COALESCE(updated_at, created_at) DESC,
                                   id DESC
                               ) AS rn
                        FROM conversation_summaries
                      ) ranked
                      WHERE ranked.rn = 1
                    )
                    """
                )
            )
        with op.batch_alter_table(
            "conversation_summaries", recreate="always"
        ) as batch_op:
            old_indexes = schema.index_names("conversation_summaries")
            # Pre-008 had uq_conversation_summaries_character_conversation.
            if (
                schema.offline
                or "uq_conversation_summaries_character_conversation" in old_indexes
            ):
                batch_op.drop_index("uq_conversation_summaries_character_conversation")
            if "uq_conversation_summaries_character_id" in old_indexes:
                batch_op.drop_index("uq_conversation_summaries_character_id")
            if has_conv_id:
                if (
                    schema.offline
                    or "ix_conversation_summaries_conversation_id" in old_indexes
                ):
                    batch_op.drop_index("ix_conversation_summaries_conversation_id")
                batch_op.drop_column("conversation_id")
            batch_op.create_index(
                "uq_conversation_summaries_character_id",
                ["character_id"],
                unique=True,
            )

    # 9) Rebuild story_events to remove conversation scope while preserving data.
    if schema.has_table("story_events") and schema.has_column(
        "story_events", "conversation_id"
    ):
        old_indexes = schema.index_names("story_events")
        with op.batch_alter_table("story_events", recreate="always") as batch_op:
            if schema.offline or "ix_story_events_conversation_id" in old_indexes:
                batch_op.drop_index("ix_story_events_conversation_id")
            batch_op.drop_column("conversation_id")


def downgrade() -> None:
    raise NotImplementedError(
        "Downgrade is not supported for 008_multi_character_conversations. "
        "This migration performs SQLite table rebuilds and destructive scope "
        "collapsing (memory/summaries/story conversation_id removal); restore a "
        "database backup to roll back safely."
    )
