"""Running without a background loop: catch up on open, plus a daily cron call."""

from datetime import date, timedelta

import pytest
from conftest import make_client, task_body
from sqlalchemy import func, select

from app.config import get_settings
from app.models import Occurrence, Task, Team


@pytest.fixture
def setting(monkeypatch):
    def set_(**env):
        for k, v in env.items():
            monkeypatch.setenv(k, v)
        get_settings.cache_clear()
    yield set_
    monkeypatch.undo()
    get_settings.cache_clear()


def _old_daily_task(db, days=10):
    team = db.scalar(select(Team))
    db.add(Task(team_id=team.id, name="old", description="", priority="low",
                responsible_id=team.creator_id, creator_id=team.creator_id, recurrence_type="permanent",
                start_date=date.today() - timedelta(days=days), weekdays=list(range(7))))
    db.commit()


def _count(db):
    return db.scalar(select(func.count()).select_from(Occurrence))


def test_cron_needs_the_secret(team, setting):
    setting(CRON_SECRET="s3cret")
    c = make_client()
    assert c.get("/api/cron/daily").status_code == 401
    assert c.get("/api/cron/daily", headers={"Authorization": "Bearer wrong"}).status_code == 401


def test_cron_is_closed_when_no_secret_is_set(team, setting):
    setting(CRON_SECRET="")
    assert make_client().get("/api/cron/daily", headers={"Authorization": "Bearer "}).status_code == 401


def test_cron_creates_missing_days(team, db, setting):
    setting(CRON_SECRET="s3cret")
    _old_daily_task(db)
    before = _count(db)
    r = make_client().get("/api/cron/daily", headers={"Authorization": "Bearer s3cret"})
    assert r.status_code == 200 and r.json()["created"] >= 10
    assert _count(db) == before + r.json()["created"]


def test_opening_the_dashboard_catches_up_when_lazy(team, db, setting):
    setting(LAZY_SCHEDULE="1")
    _old_daily_task(db)
    before = _count(db)
    assert team["clients"]["ada"].get("/api/tasks").status_code == 200
    assert _count(db) >= before + 10


def test_dashboard_does_not_create_days_when_not_lazy(team, db, setting):
    setting(LAZY_SCHEDULE="0")
    _old_daily_task(db)
    before = _count(db)
    team["clients"]["ada"].get("/api/tasks")
    assert _count(db) == before


def test_lazy_catch_up_only_touches_the_callers_team(team, db, setting):
    setting(LAZY_SCHEDULE="1")
    _old_daily_task(db)
    assert team["clients"]["ada"].post("/api/tasks", json=task_body(team["ids"])).status_code == 201
