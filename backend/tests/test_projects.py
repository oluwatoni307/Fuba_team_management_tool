from datetime import date

import pytest
from conftest import PW, task_body
from sqlalchemy.exc import IntegrityError

from app.models import Project, Task
from app.services.auth import bootstrap_team


def test_project_lifecycle_and_optional_task_assignment(team):
    ada, ids = team["clients"]["ada"], team["ids"]
    created = ada.post("/api/projects", json={"name": "Launch", "description": "First release"})
    assert created.status_code == 201
    project = created.json()
    assert project["task_count"] == 0 and project["can_edit"]
    assert ada.get(f"/api/projects/{project['id']}").json()["name"] == "Launch"

    task = ada.post(
        "/api/tasks",
        json=task_body(ids, project_id=project["id"]),
    ).json()
    assert task["project"] == {"id": project["id"], "name": "Launch"}
    cards = ada.get(f"/api/tasks?project_id={project['id']}").json()
    assert [card["id"] for card in cards] == [task["id"]]
    assert ada.get("/api/projects").json()[0]["task_count"] == 1
    assert ada.delete(f"/api/projects/{project['id']}").status_code == 409

    updated = ada.put(
        f"/api/projects/{project['id']}",
        json={"name": "Launch 2", "description": ""},
    )
    assert updated.status_code == 200 and updated.json()["name"] == "Launch 2"
    assert ada.put(f"/api/tasks/{task['id']}", json=task_body(ids)).json()["project"] == {
        "id": project["id"], "name": "Launch 2",
    }
    body = task_body(ids, project_id=None)
    assert ada.put(f"/api/tasks/{task['id']}", json=body).status_code == 200
    assert ada.delete(f"/api/projects/{project['id']}").json() == {"ok": True}


def test_project_assignment_is_team_scoped(team, db):
    other = bootstrap_team(db, "Other", "Africa/Lagos", "Eve", "eve@y.com", PW)
    project = Project(team_id=other.id, created_by=other.creator_id, name="Private")
    db.add(project)
    db.commit()
    response = team["clients"]["ada"].post(
        "/api/tasks",
        json=task_body(team["ids"], project_id=str(project.id)),
    )
    assert response.status_code == 404


def test_database_rejects_cross_team_project_reference(team, db):
    other = bootstrap_team(db, "Other", "Africa/Lagos", "Eve", "eve@y.com", PW)
    project = Project(team_id=other.id, created_by=other.creator_id, name="Private")
    db.add(project)
    db.commit()
    task = Task(
        team_id=team["team"].id, project_id=project.id,
        creator_id=team["team"].creator_id, responsible_id=team["team"].creator_id,
        name="Invalid link", description="", priority="low", recurrence_type="one_time",
        start_date=date.today(), weekdays=[],
    )
    db.add(task)
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()


def test_only_project_creator_can_edit_or_delete(team):
    ada = team["clients"]["ada"]
    project = ada.post("/api/projects", json={"name": "Shared"}).json()
    other_member = team["clients"]["tunde"]
    assert other_member.put(
        f"/api/projects/{project['id']}", json={"name": "Changed"}
    ).status_code == 403
    assert other_member.delete(f"/api/projects/{project['id']}").status_code == 403


def test_project_name_must_not_be_blank(team):
    response = team["clients"]["ada"].post("/api/projects", json={"name": "  "})
    assert response.status_code == 422
