"""Team isolation, checked against every route the app has.

A new route that is not classified here makes the test fail, so security is
the default rather than something to remember.
"""

import uuid

import pytest
from conftest import PW, make_client, task_body
from fastapi.routing import APIRoute

from app.main import app
from app.services.auth import bootstrap_team

PUBLIC = {
    ("POST", "/api/auth/login"), ("POST", "/api/auth/logout"),
    ("GET", "/api/invites/{token}"), ("POST", "/api/invites/accept"),
    ("GET", "/api/health"), ("GET", "/api/storage/{token}"), ("PUT", "/api/storage/{token}"),
    ("GET", "/api/cron/daily"),  # guarded by a secret, tested in test_cron.py
}
# Routes with no id in the path: scoped by who is signed in.
OWN_SCOPE = {
    ("GET", "/api/me"), ("PATCH", "/api/me"), ("GET", "/api/members"),
    ("GET", "/api/tasks"), ("POST", "/api/tasks"), ("POST", "/api/invites"),
    ("GET", "/api/projects"), ("POST", "/api/projects"),
    ("GET", "/api/assets"), ("POST", "/api/assets"), ("POST", "/api/assets/promote"),
}
BODIES = {
    ("PUT", "/api/tasks/{task_id}"): lambda ids: task_body(ids),
    ("PUT", "/api/tasks/{task_id}/deliverables"): lambda ids: [],
    ("PUT", "/api/occurrences/{occ_id}/deliverables/{deliverable_id}"): lambda ids: {"text_content": "x"},
    ("POST", "/api/projects"): lambda ids: {"name": "Project"},
    ("PUT", "/api/projects/{project_id}"): lambda ids: {"name": "Changed"},
    ("PATCH", "/api/assets/{asset_id}"): lambda ids: {"title": "Changed"},
    ("POST", "/api/occurrences/{occ_id}/reject"): lambda ids: {"note": "x"},
    ("POST", "/api/occurrences/{occ_id}/comments"): lambda ids: {"content": "x"},
    ("POST", "/api/occurrences/{occ_id}/artifacts/upload-url"): lambda ids: {"file_name": "a", "size": 1},
    ("POST", "/api/occurrences/{occ_id}/artifacts"): lambda ids: {"storage_key": "occ/x/y", "file_name": "a"},
}


def _routes():
    """Every route: the OpenAPI schema covers included routers, the loop covers the rest."""
    found = {(m.upper(), p) for p, ops in app.openapi()["paths"].items() for m in ops}
    found |= {(m, r.path) for r in app.routes if isinstance(r, APIRoute) for m in r.methods}
    return sorted(found)


def _fill(path, real):
    for name, value in real.items():
        path = path.replace("{" + name + "}", str(value))
    return path.replace("{token}", "x")


@pytest.fixture
def world(team, db):
    ada = team["clients"]["ada"]
    t = ada.post(
        "/api/tasks",
        json=task_body(team["ids"], deliverables=[
            {"title": "Notes", "content_type": "text", "is_required": True},
        ]),
    ).json()
    project = ada.post("/api/projects", json={"name": "Team project"}).json()
    occ = t["current_occurrence_id"]
    key = ada.post(f"/api/occurrences/{occ}/artifacts/upload-url", json={"file_name": "a", "size": 1}).json()
    ada.put(key["url"], content=b"x")
    art = ada.post(f"/api/occurrences/{occ}/artifacts",
                   json={"storage_key": key["storage_key"], "file_name": "a"}).json()
    asset = ada.post("/api/assets", json={
        "title": "Brand", "category": "brand", "owner_id": team["ids"]["ada"],
        "usage_note": "Use externally", "external_url": "https://example.com/brand",
    }).json()
    bootstrap_team(db, "Other", "Africa/Lagos", "Eve", "eve@y.com", PW)
    eve = make_client()
    eve.post("/api/auth/login", json={"email": "eve@y.com", "password": PW})
    return {
        "ids": team["ids"], "eve": eve,
        "real": {"task_id": t["id"], "occ_id": occ, "artifact_id": art["id"],
                 "project_id": project["id"], "asset_id": asset["id"],
                 "deliverable_id": t["deliverables"][0]["id"]},
    }


def test_the_route_list_is_not_empty():
    # guards the checks below against silently testing nothing
    assert len(_routes()) >= 20, _routes()
    assert ("POST", "/api/auth/login") in _routes()


def test_every_route_is_classified():
    seen = {r for r in _routes() if "{" in r[1] or r in OWN_SCOPE or r in PUBLIC}
    unknown = [r for r in _routes() if r not in seen]
    assert unknown == [], f"classify these routes: {unknown}"


@pytest.mark.parametrize("method,path", [r for r in _routes() if r not in PUBLIC])
def test_signed_out_gets_401(method, path):
    real = {k: uuid.uuid4() for k in ("task_id", "occ_id", "artifact_id", "project_id", "asset_id", "deliverable_id")}
    r = make_client().request(method, _fill(path, real), json={})
    assert r.status_code == 401


@pytest.mark.parametrize("method,path", [r for r in _routes() if r not in PUBLIC and r not in OWN_SCOPE])
def test_another_team_gets_404(world, method, path):
    body = BODIES.get((method, path), lambda ids: {})(world["ids"])
    r = world["eve"].request(method, _fill(path, world["real"]), json=body)
    assert r.status_code == 404, f"{method} {path} -> {r.status_code} {r.text}"


def test_lists_show_only_your_own_team(world):
    eve = world["eve"]
    assert eve.get("/api/tasks").json() == []
    assert [m["email"] for m in eve.get("/api/members").json()] == ["eve@y.com"]
