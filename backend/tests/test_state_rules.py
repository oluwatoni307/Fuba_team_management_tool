"""Every action, from every legal state, as the creator and as someone else."""

import itertools

import pytest
from conftest import task_body
from sqlalchemy.exc import IntegrityError

from app.models import Occurrence
from app.rules import DISPLAY, TRANSITIONS, VALID_STATES, Action, Approval, Work, allowed


def test_the_rule_table_is_consistent():
    assert set(TRANSITIONS) == set(Action)
    for t in TRANSITIONS.values():
        assert t.sources <= VALID_STATES and t.target in VALID_STATES
    assert set(DISPLAY) == VALID_STATES


CASES = list(itertools.product(Action, sorted(VALID_STATES), [True, False]))


@pytest.mark.parametrize("action,state,creator", CASES,
                         ids=[f"{a.value}-{s[0].value}/{s[1].value}-{'creator' if c else 'other'}"
                              for a, s, c in CASES])
def test_service_matches_the_rule_table(team, db, action, state, creator):
    ada, tunde = team["clients"]["ada"], team["clients"]["tunde"]
    t = ada.post("/api/tasks", json=task_body(team["ids"])).json()
    occ = db.get(Occurrence, t["current_occurrence_id"])
    occ.work_status, occ.approval_status = state[0].value, state[1].value
    db.commit()
    who = ada if creator else tunde
    body = {"note": "needs work"} if action is Action.REJECT else {}
    r = who.post(f"/api/occurrences/{occ.id}/{action.value}", json=body)
    if allowed(action, state, creator):
        assert r.status_code == 200, r.text
        got = (Work(r.json()["work_status"]), Approval(r.json()["approval_status"]))
        assert got == TRANSITIONS[action].target and got in VALID_STATES
    else:
        expect = 403 if TRANSITIONS[action].creator_only and not creator else 409
        assert r.status_code == expect


def test_database_refuses_an_illegal_state(team, db):
    ada = team["clients"]["ada"]
    t = ada.post("/api/tasks", json=task_body(team["ids"])).json()
    occ = db.get(Occurrence, t["current_occurrence_id"])
    occ.work_status, occ.approval_status = "completed", "not_applicable"
    with pytest.raises(IntegrityError):
        db.commit()
