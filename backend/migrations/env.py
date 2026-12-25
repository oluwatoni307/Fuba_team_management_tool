"""Alembic setup. The database address comes from the app's own settings."""

from alembic import context
from sqlalchemy import create_engine

from app.config import get_settings
from app.models import Base

target_metadata = Base.metadata

# Build Room shares this Supabase `public` schema with its own SQL migrations.
# Exclude its tables so Alembic autogenerate never proposes dropping them.
IGNORED_EXTERNAL_TABLES = frozenset({
    "teams", "sprints", "materials", "questions", "video_items",
    "submissions", "answers", "marks", "team_notes",
})


def include_object(object_, name, type_, reflected, compare_to) -> bool:
    if type_ == "table" and name in IGNORED_EXTERNAL_TABLES:
        return False
    return True


def run() -> None:
    url = context.config.get_main_option("sqlalchemy.url") or get_settings().database_url
    engine = create_engine(url)
    with engine.connect() as conn:
        context.configure(
            connection=conn,
            target_metadata=target_metadata,
            compare_type=True,
            include_object=include_object,
        )
        with context.begin_transaction():
            context.run_migrations()


run()
