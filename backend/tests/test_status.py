import pytest
from conftest import task_body


@pytest.fixture
def occ(team):
    """An occurrence of a task Ada created, plus the clients."""
    c = team["clients"]
    t = c["ada"].post("/api/tasks", json=task_body(team["ids"])).json()
    return {"id": t["current_occurrence_id"], "task_id": t["id"], "ids": team["ids"], "c": c}


def post(client, occ_id, action, **body):
    return client.post(f"/api/occurrences/{occ_id}/{action}", json=body or None)


def test_new_occurrence_is_pending_and_not_applicable(occ):
    o = occ["c"]["ada"].get(f"/api/occurrences/{occ['id']}").json()
    assert (o["work_status"], o["approval_status"]) == ("pending", "not_applicable")


def test_any_member_can_complete(occ):
    r = post(occ["c"]["zainab"], occ["id"], "complete")
    assert r.status_code == 200
    o = r.json()
    assert (o["work_status"], o["approval_status"]) == ("completed", "awaiting")
    assert o["completed_by"]["name"] == "Zainab" and o["completed_at"]


def test_confirmation_only_completes_without_review(occ):
    ada, tunde = occ["c"]["ada"], occ["c"]["tunde"]
    body = task_body(occ["ids"], completion_mode="confirmation_only")
    assert ada.put(f"/api/tasks/{occ['task_id']}", json=body).status_code == 200
    response = post(tunde, occ["id"], "complete")
    assert response.status_code == 200
    result = response.json()
    assert (result["work_status"], result["approval_status"], result["status"]) == (
        "completed", "not_applicable", "completed",
    )
    assert result["completion_mode"] == "confirmation_only"
    assert result["can_review"] is False
    assert post(ada, occ["id"], "approve").status_code == 409
    assert post(tunde, occ["id"], "complete").status_code == 409


def test_rejected_work_can_be_resubmitted_as_confirmation_only(occ):
    ada, tunde = occ["c"]["ada"], occ["c"]["tunde"]
    assert post(tunde, occ["id"], "complete").status_code == 200
    assert post(ada, occ["id"], "reject", note="Please revise").status_code == 200
    body = task_body(occ["ids"], completion_mode="confirmation_only")
    assert ada.put(f"/api/tasks/{occ['task_id']}", json=body).status_code == 200
    result = post(tunde, occ["id"], "complete").json()
    assert (result["work_status"], result["approval_status"], result["status"]) == (
        "completed", "not_applicable", "completed",
    )


def test_complete_twice_is_a_conflict(occ):
    post(occ["c"]["tunde"], occ["id"], "complete")
    assert post(occ["c"]["tunde"], occ["id"], "complete").status_code == 409


def test_only_the_creator_reviews(occ):
    post(occ["c"]["tunde"], occ["id"], "complete")
    for who in ("tunde", "zainab"):
        assert post(occ["c"][who], occ["id"], "approve").status_code == 403
        assert post(occ["c"][who], occ["id"], "reject", note="no").status_code == 403


def test_creator_approves_and_it_is_final(occ):
    ada = occ["c"]["ada"]
    post(occ["c"]["tunde"], occ["id"], "complete")
    o = post(ada, occ["id"], "approve").json()
    assert (o["work_status"], o["approval_status"]) == ("completed", "approved")
    assert o["approved_by"]["name"] == "Ada"
    assert post(ada, occ["id"], "approve").status_code == 409
    assert post(ada, occ["id"], "reject", note="x").status_code == 409
    assert post(occ["c"]["tunde"], occ["id"], "complete").status_code == 409


def test_cannot_review_before_completion(occ):
    ada = occ["c"]["ada"]
    assert post(ada, occ["id"], "approve").status_code == 409
    assert post(ada, occ["id"], "reject", note="x").status_code == 409


def test_reject_needs_feedback(occ):
    post(occ["c"]["tunde"], occ["id"], "complete")
    ada = occ["c"]["ada"]
    assert post(ada, occ["id"], "reject").status_code == 422
    assert post(ada, occ["id"], "reject", note="   ").status_code == 422


def test_reject_goes_back_to_pending_and_can_be_resubmitted(occ):
    ada, tunde = occ["c"]["ada"], occ["c"]["tunde"]
    post(tunde, occ["id"], "complete")
    o = post(ada, occ["id"], "reject", note="Use the new logo").json()
    assert (o["work_status"], o["approval_status"]) == ("pending", "rejected")
    assert o["completed_by"] is None
    assert any("Use the new logo" in c["content"] for c in o["comments"])
    o = post(tunde, occ["id"], "complete").json()
    assert (o["work_status"], o["approval_status"]) == ("completed", "awaiting")
    o = post(ada, occ["id"], "approve").json()
    assert [e["type"] for e in o["events"]] == ["completed", "rejected", "completed", "approved"]
