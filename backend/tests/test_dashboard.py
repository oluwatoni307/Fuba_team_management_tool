from datetime import timedelta

from conftest import task_body, today

from app.models import Occurrence


def cards(client, **params):
    return client.get("/api/tasks", params=params).json()


def test_search_filter_and_order(team):
    ada, ids = team["clients"]["ada"], team["ids"]
    a = ada.post("/api/tasks", json=task_body(ids, name="Newsletter draft")).json()
    ada.post("/api/tasks", json=task_body(ids, name="Event flyer", responsible_id=ids["zainab"]))
    ada.post("/api/tasks", json=task_body(ids, name="Future thing", start_date=str(today() + timedelta(days=5))))
    team["clients"]["tunde"].post(f"/api/occurrences/{a['current_occurrence_id']}/complete")

    assert [c["name"] for c in cards(ada)] == ["Newsletter draft", "Event flyer", "Future thing"]
    assert [c["name"] for c in cards(ada, q="flyer")] == ["Event flyer"]
    assert [c["name"] for c in cards(ada, q="100%")] == []        # not a wildcard
    assert [c["name"] for c in cards(ada, status="awaiting")] == ["Newsletter draft"]
    assert [c["name"] for c in cards(ada, status="upcoming")] == ["Future thing"]
    assert [c["name"] for c in cards(ada, responsible_id=ids["zainab"])] == ["Event flyer"]


def test_card_counts(team, db):
    ada, ids = team["clients"]["ada"], team["ids"]
    t = ada.post("/api/tasks", json=task_body(ids, recurrence_type="permanent",
                                              weekdays=list(range(7)))).json()
    today_occ = t["current_occurrence_id"]
    d0 = db.get(Occurrence, today_occ).scheduled_date
    older = [Occurrence(task_id=t["id"], scheduled_date=d0 - timedelta(days=n)) for n in (1, 2, 3)]
    older[0].work_status, older[0].approval_status = "completed", "approved"
    older[1].work_status, older[1].approval_status = "completed", "awaiting"
    db.add_all(older)
    db.commit()
    ada.post(f"/api/occurrences/{today_occ}/comments", json={"content": "a"})
    ada.post(f"/api/occurrences/{today_occ}/comments", json={"content": "b"})

    c = cards(ada)[0]
    assert c["older_open"] == 2          # one awaiting + one pending; the approved one is not open
    assert c["awaiting_count"] == 1
    assert (c["comment_count"], c["file_count"], c["people_count"]) == (2, 0, 2)
    assert c["status"] == "pending"
    hist = ada.get(f"/api/tasks/{t['id']}/occurrences").json()
    assert [h["scheduled_date"] for h in hist][0] == str(d0)
    assert len(hist) == 4
    assert len(ada.get(f"/api/tasks/{t['id']}/occurrences", params={"limit": 2}).json()) == 2
    before = ada.get(f"/api/tasks/{t['id']}/occurrences", params={"before": str(d0)}).json()
    assert len(before) == 3
