from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from conftest import task_body, today
from sqlalchemy import select

from app.models import Occurrence, OccurrenceDeliverable, TaskDeliverable
from app.services.occurrences import run_scheduler


def item(title, **overrides):
    value = {
        "title": title, "description": f"Instructions for {title}",
        "content_type": "text", "is_required": True,
    }
    return value | overrides


def test_task_creation_snapshots_deliverables_atomically(team, db):
    ada, ids = team["clients"]["ada"], team["ids"]
    response = ada.post(
        "/api/tasks",
        json=task_body(ids, deliverables=[
            item("Report"), item("Link", content_type="url", is_required=False),
        ]),
    )
    assert response.status_code == 201, response.text
    task = response.json()
    assert [d["title"] for d in task["deliverables"]] == ["Report", "Link"]
    occurrence = ada.get(f"/api/occurrences/{task['current_occurrence_id']}").json()
    assert [(d["title"], d["position"], d["is_required"]) for d in occurrence["deliverables"]] == [
        ("Report", 0, True), ("Link", 1, False),
    ]
    assert all(d["source_deliverable_id"] for d in occurrence["deliverables"])
    assert db.scalar(select(OccurrenceDeliverable.id).where(
        OccurrenceDeliverable.occurrence_id == task["current_occurrence_id"]
    ))


def test_replace_archives_removed_definitions_and_future_occurrences_snapshot_changes(team, db):
    ada, ids = team["clients"]["ada"], team["ids"]
    body = task_body(ids, recurrence_type="permanent", weekdays=list(range(7)),
                     deliverables=[item("Original")])
    task = ada.post("/api/tasks", json=body).json()
    original_id = task["deliverables"][0]["id"]
    first_occurrence_id = task["current_occurrence_id"]

    replaced = ada.put(
        f"/api/tasks/{task['id']}/deliverables",
        json=[item("Revised", id=original_id), item("New file", content_type="file")],
    )
    assert replaced.status_code == 200, replaced.text
    assert [d["title"] for d in replaced.json()["deliverables"]] == ["Revised", "New file"]

    before = ada.get(f"/api/occurrences/{first_occurrence_id}").json()["deliverables"]
    assert [d["title"] for d in before] == ["Original"]

    next_day = today() + timedelta(days=1)
    now = datetime.combine(next_day, time(12), ZoneInfo("Africa/Lagos"))
    assert run_scheduler(db, now=now, team=team["team"]) == 1
    assert run_scheduler(db, now=now, team=team["team"]) == 0
    occurrence = db.scalar(
        select(Occurrence).where(
            Occurrence.task_id == task["id"], Occurrence.scheduled_date == next_day,
        )
    )
    assert occurrence is not None
    after = ada.get(f"/api/occurrences/{occurrence.id}").json()["deliverables"]
    assert [d["title"] for d in after] == ["Revised", "New file"]
    assert [d["position"] for d in after] == [0, 1]

    empty = ada.put(f"/api/tasks/{task['id']}/deliverables", json=[])
    assert empty.status_code == 200 and empty.json()["deliverables"] == []
    archived = db.scalars(select(TaskDeliverable).where(
        TaskDeliverable.task_id == task["id"], TaskDeliverable.is_archived.is_(True),
    )).all()
    assert len(archived) == 2
    assert [d["title"] for d in ada.get(f"/api/occurrences/{occurrence.id}").json()["deliverables"]] == [
        "Revised", "New file",
    ]


def test_one_time_date_can_move_without_changing_its_deliverable_snapshot(team, db):
    ada, ids = team["clients"]["ada"], team["ids"]
    task = ada.post(
        "/api/tasks",
        json=task_body(ids, deliverables=[item("Fixed expectation")]),
    ).json()
    new_date = today() + timedelta(days=3)
    body = task_body(ids, start_date=str(new_date))
    updated = ada.put(f"/api/tasks/{task['id']}", json=body)
    assert updated.status_code == 200
    occurrence = db.scalar(select(Occurrence).where(Occurrence.task_id == task["id"]))
    assert occurrence is not None and occurrence.scheduled_date == new_date
    occurrence_id = occurrence.id
    snapshot = ada.get(f"/api/occurrences/{occurrence_id}").json()["deliverables"]
    assert [entry["title"] for entry in snapshot] == ["Fixed expectation"]


def test_deliverable_replacement_rejects_duplicate_and_foreign_ids(team):
    ada, ids = team["clients"]["ada"], team["ids"]
    first = ada.post("/api/tasks", json=task_body(ids, deliverables=[item("First")])).json()
    second = ada.post("/api/tasks", json=task_body(ids, deliverables=[item("Second")])).json()
    first_id = first["deliverables"][0]["id"]
    second_id = second["deliverables"][0]["id"]
    duplicate = ada.put(
        f"/api/tasks/{first['id']}/deliverables",
        json=[item("One", id=first_id), item("Two", id=first_id)],
    )
    assert duplicate.status_code == 422
    foreign = ada.put(
        f"/api/tasks/{first['id']}/deliverables",
        json=[item("Wrong task", id=second_id)],
    )
    assert foreign.status_code == 422
    assert ada.get(f"/api/tasks/{first['id']}").json()["deliverables"][0]["title"] == "First"
    assert second["id"] != first["id"]


def test_deliverable_replacement_is_creator_only(team):
    ada, tunde = team["clients"]["ada"], team["clients"]["tunde"]
    task = ada.post("/api/tasks", json=task_body(team["ids"])).json()
    assert tunde.put(f"/api/tasks/{task['id']}/deliverables", json=[item("No")]).status_code == 403


def test_task_update_rejects_deliverables_that_require_the_dedicated_endpoint(team):
    ada, ids = team["clients"]["ada"], team["ids"]
    task = ada.post(
        "/api/tasks",
        json=task_body(ids, deliverables=[item("Original")]),
    ).json()

    response = ada.put(
        f"/api/tasks/{task['id']}",
        json=task_body(ids, deliverables=[item("Replacement")]),
    )

    assert response.status_code == 422
    assert "deliverables endpoint" in response.json()["detail"]
    current = ada.get(f"/api/tasks/{task['id']}").json()
    assert [deliverable["title"] for deliverable in current["deliverables"]] == ["Original"]
