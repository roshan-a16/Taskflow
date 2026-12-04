import os

# Must be set before the app is imported: tests run on an isolated in-memory database.
os.environ["MONGODB_URL"] = "mongomock://localhost"  # in-memory MongoDB double (no server needed)
os.environ["SEED_DEMO"] = "false"
os.environ["BCRYPT_ROUNDS"] = "4"  # fast hashing in tests
os.environ["SECRET_KEY"] = "test-secret-key-test-secret-key-1234"

from datetime import date, timedelta  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import COLLECTIONS, db, ensure_indexes, insert, utcnow  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Role  # noqa: E402
from app.security import hash_password  # noqa: E402

PASSWORD = "Passw0rdTest"


@pytest.fixture(autouse=True)
def fresh_db():
    for name in COLLECTIONS:
        db[name].drop()
    ensure_indexes()
    yield


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def make_user(name: str, email: str, role: Role) -> int:
    return insert("users", {"name": name, "email": email, "role": role.value, "is_active": True,
                            "password_hash": hash_password(PASSWORD), "created_at": utcnow()})["_id"]


def auth(client: TestClient, email: str) -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def world(client):
    """admin, two PMs, two developers; project A (pm1, dev1+dev2), project B (pm2, dev2)."""
    ids = {
        "admin": make_user("Admin", "admin@t.com", Role.admin),
        "pm1": make_user("PM One", "pm1@t.com", Role.project_manager),
        "pm2": make_user("PM Two", "pm2@t.com", Role.project_manager),
        "dev1": make_user("Dev One", "dev1@t.com", Role.developer),
        "dev2": make_user("Dev Two", "dev2@t.com", Role.developer),
    }
    h = {k: auth(client, f"{k}@t.com") for k in ids}
    today = date.today()

    def project(name, manager, devs):
        r = client.post("/api/projects", headers=h["admin"], json={
            "name": name, "start_date": str(today), "end_date": str(today + timedelta(days=30)),
            "manager_id": ids[manager], "developer_ids": [ids[d] for d in devs]})
        assert r.status_code == 201, r.text
        return r.json()["id"]

    return {"ids": ids, "h": h, "pa": project("Project A", "pm1", ["dev1", "dev2"]), "pb": project("Project B", "pm2", ["dev2"])}


def new_task(client, world, project="pa", assignee="dev1", **over):
    body = {"title": "Build login", "project_id": world[project], "assignee_id": world["ids"][assignee],
            "priority": "High", "due_date": str(date.today() + timedelta(days=5))}
    body.update(over)
    return client.post("/api/tasks", headers=world["h"]["pm1" if project == "pa" else "pm2"], json=body)
