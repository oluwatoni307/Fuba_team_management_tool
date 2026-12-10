import os
import tempfile

# Settings must be in place before the app is imported.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres@/teamtasks_test?host=/tmp&port=5433")
os.environ["STORAGE_DIR"] = tempfile.mkdtemp(prefix="tt-files-")
os.environ["SCHEDULER_ENABLED"] = "0"
os.environ["MAX_UPLOAD_BYTES"] = str(1024 * 1024)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import SessionLocal, engine  # noqa: E402
from app.deps import Ctx  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402
from app.services.auth import bootstrap_team, create_invite  # noqa: E402

PW = "correct-horse-battery"


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


def make_client() -> TestClient:
    c = TestClient(app)
    c.headers["X-Requested-With"] = "tt"
    return c


def sign_in(email: str) -> TestClient:
    c = make_client()
    r = c.post("/api/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    return c


@pytest.fixture
def team(db):
    """A team with its creator (Ada) and two invited members (Tunde, Zainab)."""
    from app.models import Team, User
    t = bootstrap_team(db, "Studio", "Africa/Lagos", "Ada", "ada@x.com", PW)
    ada = db.get(User, t.creator_id)
    ctx = Ctx(user=ada, team=db.get(Team, t.id))
    people = {"ada": sign_in("ada@x.com")}
    for name in ("tunde", "zainab"):
        token = create_invite(db, ctx, f"{name}@x.com")
        c = make_client()
        r = c.post("/api/invites/accept",
                   json={"token": token, "name": name.title(), "password": PW})
        assert r.status_code == 200, r.text
        people[name] = c
    ids = {k: v.get("/api/me").json()["id"] for k, v in people.items()}
    return {"clients": people, "ids": ids, "team": t}


def today():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("Africa/Lagos")).date()


def task_body(ids, **over):
    body = {"name": "Daily post", "description": "d", "priority": "high",
            "responsible_id": ids["tunde"], "participant_ids": [ids["zainab"]],
            "recurrence_type": "one_time", "start_date": str(today()),
            "end_date": None, "weekdays": []}
    body.update(over)
    return body
