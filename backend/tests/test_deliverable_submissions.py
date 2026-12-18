from conftest import task_body
from sqlalchemy import func, select

from app.models import DeliverableSubmission


def _deliverables(ids):
    task = task_body(ids)
    task["deliverables"] = [
        {"title": "Notes", "content_type": "text", "is_required": True},
        {"title": "Published page", "content_type": "url", "is_required": True},
        {"title": "Optional appendix", "content_type": "file", "is_required": False},
    ]
    return task


def _occurrence(team, body=None):
    response = team["clients"]["ada"].post(
        "/api/tasks", json=body or _deliverables(team["ids"])
    )
    assert response.status_code == 201, response.text
    task = response.json()
    occurrence = team["clients"]["ada"].get(
        f"/api/occurrences/{task['current_occurrence_id']}"
    ).json()
    return task, occurrence


def test_required_submissions_gate_completion_and_resubmission_replaces_current(team, db):
    task, occurrence = _occurrence(team)
    ada, tunde = team["clients"]["ada"], team["clients"]["tunde"]
    text_item, url_item, optional_item = occurrence["deliverables"]
    blocked = tunde.post(f"/api/occurrences/{occurrence['id']}/complete")
    assert blocked.status_code == 422
    assert "Notes" in blocked.json()["detail"]
    assert not ada.get(f"/api/occurrences/{occurrence['id']}").json()["can_complete"]

    text_url = f"/api/occurrences/{occurrence['id']}/deliverables/{text_item['id']}"
    response = tunde.put(text_url, json={"text_content": "  Initial notes  "})
    assert response.status_code == 200
    submission = response.json()["deliverables"][0]["submission"]
    assert submission["text_content"] == "Initial notes"
    submission_id = submission["id"]

    response = ada.put(text_url, json={"text_content": "Revised notes"})
    assert response.status_code == 200
    assert response.json()["deliverables"][0]["submission"]["id"] == submission_id
    assert response.json()["deliverables"][0]["submission"]["text_content"] == "Revised notes"

    url = f"/api/occurrences/{occurrence['id']}/deliverables/{url_item['id']}"
    response = tunde.put(url, json={"url": "https://example.com/report"})
    assert response.status_code == 200
    assert response.json()["can_complete"] is True
    complete = tunde.post(f"/api/occurrences/{occurrence['id']}/complete")
    assert complete.status_code == 200
    assert complete.json()["approval_status"] == "awaiting"
    assert db.scalar(
        select(func.count()).select_from(DeliverableSubmission)
        .where(DeliverableSubmission.occurrence_id == occurrence["id"])
    ) == 2
    assert optional_item["submission"] is None


def test_submission_content_type_and_exactly_one_value_are_enforced(team):
    _, occurrence = _occurrence(team)
    ada = team["clients"]["ada"]
    text_item, url_item, _ = occurrence["deliverables"]
    text_url = f"/api/occurrences/{occurrence['id']}/deliverables/{text_item['id']}"
    assert ada.put(text_url, json={"url": "https://example.com"}).status_code == 422
    assert ada.put(text_url, json={"text_content": "text", "url": "https://example.com"}).status_code == 422
    assert ada.put(text_url, json={"text_content": "   "}).status_code == 422
    url = f"/api/occurrences/{occurrence['id']}/deliverables/{url_item['id']}"
    assert ada.put(url, json={"url": "not a URL"}).status_code == 422


def test_file_submission_reuses_occurrence_artifact_and_checks_ownership(team):
    body = task_body(team["ids"])
    body["deliverables"] = [
        {"title": "Report file", "content_type": "file", "is_required": True},
    ]
    _, occurrence = _occurrence(team, body)
    ada = team["clients"]["ada"]
    deliverable = occurrence["deliverables"][0]

    other_task, other_occurrence = _occurrence(team, task_body(team["ids"], name="Other work"))
    other_id = other_occurrence["id"]
    upload_target = ada.post(
        f"/api/occurrences/{other_id}/artifacts/upload-url",
        json={"file_name": "report.pdf", "size": 4},
    ).json()
    assert ada.put(upload_target["url"], content=b"data").status_code == 200
    artifact = ada.post(
        f"/api/occurrences/{other_id}/artifacts",
        json={"storage_key": upload_target["storage_key"], "file_name": "report.pdf",
              "file_type": "application/pdf"},
    ).json()
    submit_url = f"/api/occurrences/{occurrence['id']}/deliverables/{deliverable['id']}"
    assert ada.put(submit_url, json={"artifact_id": artifact["id"]}).status_code == 422

    upload_target = ada.post(
        f"/api/occurrences/{occurrence['id']}/artifacts/upload-url",
        json={"file_name": "report.pdf", "size": 4},
    ).json()
    assert ada.put(upload_target["url"], content=b"data").status_code == 200
    artifact = ada.post(
        f"/api/occurrences/{occurrence['id']}/artifacts",
        json={"storage_key": upload_target["storage_key"], "file_name": "report.pdf",
              "file_type": "application/pdf"},
    ).json()
    submitted = ada.put(submit_url, json={"artifact_id": artifact["id"]})
    assert submitted.status_code == 200
    result = submitted.json()
    assert result["can_complete"]
    assert result["artifacts"][0]["id"] == result["deliverables"][0]["submission"]["artifact"]["id"]
    assert other_task["id"]


def test_submission_must_belong_to_the_occurrence_and_unlocks_only_before_completion(team):
    task, occurrence = _occurrence(team)
    ada = team["clients"]["ada"]
    item = occurrence["deliverables"][0]
    wrong_id = task["deliverables"][0]["id"]
    assert ada.put(
        f"/api/occurrences/{occurrence['id']}/deliverables/{wrong_id}",
        json={"text_content": "wrong id"},
    ).status_code == 404
    response = ada.put(
        f"/api/occurrences/{occurrence['id']}/deliverables/{item['id']}",
        json={"text_content": "notes"},
    )
    assert response.status_code == 200
    assert ada.post(f"/api/occurrences/{occurrence['id']}/complete").status_code == 422
    url_item = occurrence["deliverables"][1]
    assert ada.put(
        f"/api/occurrences/{occurrence['id']}/deliverables/{url_item['id']}",
        json={"url": "https://example.com"},
    ).status_code == 200
    assert ada.post(f"/api/occurrences/{occurrence['id']}/complete").status_code == 200
    assert ada.put(
        f"/api/occurrences/{occurrence['id']}/deliverables/{item['id']}",
        json={"text_content": "after complete"},
    ).status_code == 409
