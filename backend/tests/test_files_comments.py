import pytest
from conftest import PW, make_client, task_body


@pytest.fixture
def occ(team):
    c = team["clients"]
    t = c["ada"].post("/api/tasks", json=task_body(team["ids"])).json()
    return {"id": t["current_occurrence_id"], "c": c, "task": t}


def upload(client, occ_id, data=b"hello", name="a.txt", ctype="text/plain"):
    r = client.post(f"/api/occurrences/{occ_id}/artifacts/upload-url",
                    json={"file_name": name, "size": len(data)})
    assert r.status_code == 200, r.text
    target = r.json()
    put = client.put(target["url"], content=data)
    assert put.status_code == 200, put.text
    return target["storage_key"], client.post(
        f"/api/occurrences/{occ_id}/artifacts",
        json={"storage_key": target["storage_key"], "file_name": name, "file_type": ctype})


def test_member_uploads_and_downloads(occ):
    key, r = upload(occ["c"]["zainab"], occ["id"], b"hello world")
    assert r.status_code == 201 and r.json()["size"] == 11
    art = r.json()["id"]
    d = occ["c"]["tunde"].get(f"/api/artifacts/{art}/download", follow_redirects=False)
    assert d.status_code == 302
    got = occ["c"]["tunde"].get(d.headers["location"])
    assert got.content == b"hello world"
    assert got.headers["content-disposition"].startswith("attachment")


def test_outsiders_cannot_upload_or_download(occ, db):
    from app.services.auth import bootstrap_team
    bootstrap_team(db, "Other", "Africa/Lagos", "Eve", "eve@y.com", PW)
    eve = make_client()
    eve.post("/api/auth/login", json={"email": "eve@y.com", "password": PW})
    _, r = upload(occ["c"]["ada"], occ["id"])
    art = r.json()["id"]
    assert eve.get(f"/api/artifacts/{art}/download", follow_redirects=False).status_code == 404
    assert eve.post(f"/api/occurrences/{occ['id']}/artifacts/upload-url",
                    json={"file_name": "x", "size": 1}).status_code == 404
    assert make_client().get(f"/api/artifacts/{art}/download").status_code == 401


def test_too_big_is_refused_before_and_during_upload(occ):
    ada = occ["c"]["ada"]
    r = ada.post(f"/api/occurrences/{occ['id']}/artifacts/upload-url",
                 json={"file_name": "big", "size": 2 * 1024 * 1024})
    assert r.status_code == 413
    target = ada.post(f"/api/occurrences/{occ['id']}/artifacts/upload-url",
                      json={"file_name": "big", "size": 10}).json()
    assert ada.put(target["url"], content=b"x" * (2 * 1024 * 1024)).status_code == 413


def test_cannot_register_a_file_that_was_never_uploaded_or_belongs_elsewhere(occ, team):
    ada = occ["c"]["ada"]
    t = ada.post("/api/tasks", json=task_body(team["ids"], name="Other")).json()
    key, _ = upload(ada, t["current_occurrence_id"])
    r = ada.post(f"/api/occurrences/{occ['id']}/artifacts",
                 json={"storage_key": key, "file_name": "a", "file_type": "text/plain"})
    assert r.status_code == 422
    r = ada.post(f"/api/occurrences/{occ['id']}/artifacts",
                 json={"storage_key": f"occ/{occ['id']}/nothing", "file_name": "a"})
    assert r.status_code == 422


def test_forged_and_expired_links_do_not_work(occ):
    assert occ["c"]["ada"].get("/api/storage/not-a-token").status_code == 403
    assert make_client().put("/api/storage/not-a-token", content=b"x").status_code == 403


def test_dangerous_uploads_are_refused_and_pdf_never_inline(occ):
    ada = occ["c"]["ada"]
    assert ada.post(f"/api/occurrences/{occ['id']}/artifacts/upload-url",
                    json={"file_name": "x.html", "size": 10}).status_code == 422
    assert ada.post(f"/api/occurrences/{occ['id']}/artifacts/upload-url",
                    json={"file_name": "x.svg", "size": 10}).status_code == 422
    _, r = upload(ada, occ["id"], b"%PDF-1.4\n", "doc.pdf", "application/pdf")
    assert r.status_code == 201
    d = ada.get(f"/api/artifacts/{r.json()['id']}/download?inline=true", follow_redirects=False)
    got = ada.get(d.headers["location"])
    assert got.headers["content-disposition"].startswith("attachment")
    assert got.headers["x-content-type-options"] == "nosniff"


def test_comments_stay_on_their_own_occurrence(team, db):
    from datetime import timedelta

    from app.models import Occurrence
    ada, ids = team["clients"]["ada"], team["ids"]
    t = ada.post("/api/tasks", json=task_body(ids, recurrence_type="permanent",
                                              weekdays=list(range(7)))).json()
    first = t["current_occurrence_id"]
    o2 = Occurrence(task_id=t["id"], scheduled_date=db.get(Occurrence, first).scheduled_date - timedelta(days=1))
    db.add(o2)
    db.commit()
    ada.post(f"/api/occurrences/{first}/comments", json={"content": "  today's note "})
    team["clients"]["tunde"].post(f"/api/occurrences/{o2.id}/comments", json={"content": "yesterday"})
    a = ada.get(f"/api/occurrences/{first}").json()["comments"]
    b = ada.get(f"/api/occurrences/{o2.id}").json()["comments"]
    assert [c["content"] for c in a] == ["today's note"]
    assert [c["content"] for c in b] == ["yesterday"] and b[0]["author"]["name"] == "Tunde"
    assert ada.post(f"/api/occurrences/{first}/comments", json={"content": "   "}).status_code in (422,)
