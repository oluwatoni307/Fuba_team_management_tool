"""Two things happening at the same moment."""

import threading
from datetime import date, timedelta

from conftest import PW, make_client, task_body
from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import Occurrence, Task, Team
from app.services.occurrences import run_scheduler

ROUNDS = 8


def _login(email):
    c = make_client()
    assert c.post("/api/auth/login", json={"email": email, "password": PW}).status_code == 200
    return c


def test_two_people_cannot_both_complete_the_same_work(team):
    ada = team["clients"]["ada"]
    occs = [ada.post("/api/tasks", json=task_body(team["ids"], name=f"t{i}")).json()["current_occurrence_id"]
            for i in range(ROUNDS)]
    a, b = _login("tunde@x.com"), _login("zainab@x.com")
    outcomes = []
    for occ in occs:
        gate, got = threading.Barrier(2), []

        def go(client, occ=occ, gate=gate, got=got):
            gate.wait()
            got.append(client.post(f"/api/occurrences/{occ}/complete").status_code)

        threads = [threading.Thread(target=go, args=(c,)) for c in (a, b)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        outcomes.append(sorted(got))
    assert outcomes == [[200, 409]] * ROUNDS


def test_two_scheduler_runs_at_once_create_each_day_once(team, db):
    team_row = db.scalar(select(Team))
    start = date.today() - timedelta(days=40)
    for i in range(3):
        db.add(Task(team_id=team_row.id, name=f"d{i}", description="", priority="low",
                    responsible_id=team_row.creator_id, creator_id=team_row.creator_id,
                    recurrence_type="permanent", start_date=start, weekdays=list(range(7))))
    db.commit()
    errors, gate = [], threading.Barrier(2)

    def go():
        try:
            with SessionLocal() as s:
                gate.wait()
                run_scheduler(s)
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    threads = [threading.Thread(target=go) for _ in range(2)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert errors == []
    total = db.scalar(select(func.count()).select_from(Occurrence))
    distinct = db.scalar(select(func.count(func.distinct(func.concat(Occurrence.task_id, Occurrence.scheduled_date)))))
    assert total == distinct and total >= 3 * 40
