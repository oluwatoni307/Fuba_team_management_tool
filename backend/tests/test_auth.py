from conftest import PW, make_client, sign_in, task_body


def test_wrong_password_and_unknown_email_look_the_same(team):
    c = make_client()
    a = c.post("/api/auth/login", json={"email": "ada@x.com", "password": "nope-nope-nope"})
    b = c.post("/api/auth/login", json={"email": "who@x.com", "password": "nope-nope-nope"})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()


def test_outsiders_get_nothing(team):
    c = make_client()
    for path in ("/api/me", "/api/tasks", "/api/members"):
        assert c.get(path).status_code == 401


def test_changing_requests_need_the_app_header(team):
    c = sign_in("ada@x.com")
    del c.headers["X-Requested-With"]
    assert c.post("/api/auth/logout").status_code == 403


def test_only_team_creator_invites(team):
    r = team["clients"]["tunde"].post("/api/invites", json={"email": "new@x.com"})
    assert r.status_code == 403
    r = team["clients"]["ada"].post("/api/invites", json={"email": "new@x.com"})
    assert r.status_code == 200 and r.json()["token"]


def test_invite_works_once_and_sets_a_session(team):
    ada = team["clients"]["ada"]
    token = ada.post("/api/invites", json={"email": "Kemi@X.com"}).json()["token"]
    c = make_client()
    assert c.get(f"/api/invites/{token}").json()["email"] == "kemi@x.com"
    assert c.post("/api/invites/accept", json={"token": token, "name": "Kemi",
                                                "password": PW}).status_code == 200
    assert c.get("/api/me").json()["email"] == "kemi@x.com"
    again = make_client().post("/api/invites/accept",
                               json={"token": token, "name": "K", "password": PW})
    assert again.status_code == 404


def test_short_password_refused(team):
    token = team["clients"]["ada"].post("/api/invites", json={"email": "k@x.com"}).json()["token"]
    r = make_client().post("/api/invites/accept",
                           json={"token": token, "name": "K", "password": "short"})
    assert r.status_code == 422


def test_other_team_sees_none_of_it(team, db):
    from app.services.auth import bootstrap_team
    bootstrap_team(db, "Other", "Africa/Lagos", "Eve", "eve@y.com", PW)
    t = team["clients"]["ada"].post("/api/tasks", json=task_body(team["ids"])).json()
    eve = make_client()
    eve.post("/api/auth/login", json={"email": "eve@y.com", "password": PW})
    assert eve.get("/api/tasks").json() == []
    assert eve.get(f"/api/tasks/{t['id']}").status_code == 404
    assert eve.get(f"/api/occurrences/{t['current_occurrence_id']}").status_code == 404
