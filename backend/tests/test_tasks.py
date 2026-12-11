from datetime import date, timedelta

import pytest
from conftest import task_body, today


def test_create_then_view(team):
    ada, ids = team["clients"]["ada"], team["ids"]
    r = ada.post("/api/tasks", json=task_body(ids))
    assert r.status_code == 201
    t = r.json()
    assert t["can_edit"] and t["creator"]["id"] == ids["ada"]
    assert {p["id"] for p in t["participants"]} == {ids["zainab"]}
    occ = ada.get(f"/api/occurrences/{t['current_occurrence_id']}").json()
    assert occ["status"] == "pending"


def test_anyone_can_create_and_sees_every_task(team):
    ids = team["ids"]
    team["clients"]["tunde"].post("/api/tasks", json=task_body(ids, name="From Tunde"))
    names = [c["name"] for c in team["clients"]["zainab"].get("/api/tasks").json()]
    assert names == ["From Tunde"]


def test_non_creator_cannot_edit_even_through_the_api(team):
    ids = team["ids"]
    t = team["clients"]["ada"].post("/api/tasks", json=task_body(ids)).json()
    for who in ("tunde", "zainab"):
        r = team["clients"][who].put(f"/api/tasks/{t['id']}", json=task_body(ids, name="Hacked"))
        assert r.status_code == 403
    assert team["clients"]["ada"].get(f"/api/tasks/{t['id']}").json()["name"] == "Daily post"
    assert not team["clients"]["tunde"].get(f"/api/tasks/{t['id']}").json()["can_edit"]


@pytest.mark.parametrize("over", [
    {"start_date": str(today() - timedelta(days=1))},
    {"name": ""},
    {"priority": "urgent"},
    {"recurrence_type": "permanent", "weekdays": []},
    {"recurrence_type": "period", "weekdays": [1], "end_date": None},
    {"responsible_id": "00000000-0000-0000-0000-000000000000"},
])
def test_bad_input_is_refused(team, over):
    r = team["clients"]["ada"].post("/api/tasks", json=task_body(team["ids"], **over))
    assert r.status_code == 422


def test_cannot_assign_someone_outside_the_team(team, db):
    from conftest import PW

    from app.models import User
    from app.services.auth import bootstrap_team
    bootstrap_team(db, "Other", "Africa/Lagos", "Eve", "eve@y.com", PW)
    eve = str(db.query(User).filter_by(email="eve@y.com").one().id)
    r = team["clients"]["ada"].post("/api/tasks", json=task_body(team["ids"], participant_ids=[eve]))
    assert r.status_code == 422


def test_editing_the_schedule_keeps_history(team):
    ada, ids = team["clients"]["ada"], team["ids"]
    body = task_body(ids, recurrence_type="permanent", weekdays=list(range(7)))
    t = ada.post("/api/tasks", json=body).json()
    cur = t["current_occurrence_id"]
    # Stop it from the end of today: the end date makes it a "period" task.
    body.update(recurrence_type="period", end_date=str(today()))
    r = ada.put(f"/api/tasks/{t['id']}", json=body)
    assert r.status_code == 200 and r.json()["end_date"] == str(today())
    hist = ada.get(f"/api/tasks/{t['id']}/occurrences").json()
    assert [h["id"] for h in hist] == [cur]
    body.update(end_date=str(today() - timedelta(days=1)))
    assert ada.put(f"/api/tasks/{t['id']}", json=body).status_code == 422


def test_one_time_date_moves_only_while_untouched(team):
    ada, ids = team["clients"]["ada"], team["ids"]
    later = str(today() + timedelta(days=3))
    t = ada.post("/api/tasks", json=task_body(ids)).json()
    assert ada.put(f"/api/tasks/{t['id']}", json=task_body(ids, start_date=later)).status_code == 200
    assert ada.get(f"/api/tasks/{t['id']}/occurrences").json() == []   # not due yet
    t2 = ada.post("/api/tasks", json=task_body(ids)).json()
    ada.post(f"/api/occurrences/{t2['current_occurrence_id']}/comments", json={"content": "hi"})
    assert ada.put(f"/api/tasks/{t2['id']}", json=task_body(ids, start_date=later)).status_code == 409


def test_recurring_weekday_edit_removes_unspent_future_occurrences(team):
    ada, ids = team["clients"]["ada"], team["ids"]
    body = task_body(
        ids,
        recurrence_type="permanent",
        weekdays=list(range(7)),
    )
    task = ada.post("/api/tasks", json=body).json()
    body["weekdays"] = [0]
    r = ada.put(f"/api/tasks/{task['id']}", json=body)
    assert r.status_code == 200
    history = ada.get(f"/api/tasks/{task['id']}/occurrences").json()
    future = [item for item in history if item["scheduled_date"] >= str(today())]
    assert all(
        date.fromisoformat(item["scheduled_date"]).weekday() == 0
        for item in future
    )
