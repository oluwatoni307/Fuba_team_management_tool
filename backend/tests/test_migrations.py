"""The migrations must build exactly the schema the models describe."""

import os

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

from app.models import Base

SCRATCH = "teamtasks_migration_scratch"


@pytest.fixture
def scratch_url():
    base = make_url(os.environ["DATABASE_URL"])
    admin = create_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        c.execute(text(f"drop database if exists {SCRATCH} with (force)"))
        c.execute(text(f"create database {SCRATCH}"))
    yield base.set(database=SCRATCH).render_as_string(hide_password=False)
    with admin.connect() as c:
        c.execute(text(f"drop database if exists {SCRATCH} with (force)"))


def _config(url):
    root = os.path.dirname(os.path.dirname(__file__))
    cfg = Config(os.path.join(root, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(root, "migrations"))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return cfg


def test_migrations_match_models_and_guard_the_state(scratch_url):
    command.upgrade(_config(scratch_url), "head")
    engine = create_engine(scratch_url)
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
        assert diff == [], f"models and migrations disagree: {diff}"
    with engine.begin() as conn, pytest.raises(IntegrityError):
        conn.execute(text(
            "insert into \"user\"(id,email,name,password_hash) values (gen_random_uuid(),'a','a','a')"))
        conn.execute(text(
            "insert into team(id,name,timezone,creator_id) select gen_random_uuid(),'t','UTC',id from \"user\""))
        conn.execute(text(
            "insert into task(id,team_id,name,description,priority,responsible_id,creator_id,"
            "recurrence_type,start_date,weekdays) select gen_random_uuid(),t.id,'n','','low',t.creator_id,"
            "t.creator_id,'one_time',current_date,'{}' from team t"))
        conn.execute(text(
            "insert into occurrence(id,task_id,scheduled_date,work_status,approval_status) "
            "select gen_random_uuid(),id,current_date,'completed','not_applicable' from task"))


def test_migrations_can_be_undone(scratch_url):
    cfg = _config(scratch_url)
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    with create_engine(scratch_url).connect() as conn:
        left = conn.execute(text(
            "select count(*) from information_schema.tables "
            "where table_schema='public' and table_name <> 'alembic_version'")).scalar()
    assert left == 0
