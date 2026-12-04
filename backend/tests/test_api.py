from datetime import date, timedelta

import jwt

from app.config import settings
from tests.conftest import PASSWORD, new_task


# ---------------- Authentication ----------------
def test_register_login_and_me(client):
    r = client.post("/api/auth/register", json={"name": "New Dev", "email": "New@Dev.com", "password": "Secret123"})
    assert r.status_code == 201
    body = r.json()
    assert body["user"]["role"] == "developer" and body["user"]["email"] == "new@dev.com"
    assert "password" not in str(body)

    r = client.post("/api/auth/login", json={"email": "new@dev.com", "password": "Secret123"})
    assert r.status_code == 200
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"})
    assert me.status_code == 200 and me.json()["name"] == "New Dev"


def test_login_failures_and_duplicate_registration(client):
    client.post("/api/auth/register", json={"name": "Dup", "email": "dup@t.com", "password": "Secret123"})
    assert client.post("/api/auth/register", json={"name": "Dup", "email": "dup@t.com", "password": "Secret123"}).status_code == 409
    assert client.post("/api/auth/login", json={"email": "dup@t.com", "password": "WrongPass1"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "nobody@t.com", "password": "Secret123"}).status_code == 401


def test_invalid_registration_input(client):
    assert client.post("/api/auth/register", json={"name": "A", "email": "not-an-email", "password": "x"}).status_code == 422
    r = client.post("/api/auth/register", json={"name": "Valid Name", "email": "v@t.com", "password": "onlyletters"})
    assert r.status_code == 422 and "errors" in r.json()


def test_missing_and_forged_tokens_are_rejected(client, world):
    assert client.get("/api/projects").status_code == 401
    assert client.get("/api/projects", headers={"Authorization": "Bearer garbage"}).status_code == 401
    forged = jwt.encode({"sub": str(world["ids"]["admin"]), "role": "admin"}, "wrong-secret", algorithm=settings.ALGORITHM)
    assert client.get("/api/users", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


# ---------------- Role-based authorization ----------------
def test_only_admin_manages_users_and_projects(client, world):
    h, today = world["h"], str(date.today())
    payload = {"name": "X Project", "start_date": today, "end_date": today}
    for role in ("pm1", "dev1"):
        assert client.post("/api/projects", headers=h[role], json=payload).status_code == 403
        assert client.get("/api/users", headers=h[role]).status_code == 403
        assert client.delete(f"/api/projects/{world['pa']}", headers=h[role]).status_code == 403
    assert client.post("/api/users", headers=h["admin"], json={"name": "Made PM", "email": "mp@t.com", "password": "Secret123", "role": "project_manager"}).status_code == 201


# ---------------- Project CRUD ----------------
def test_project_crud_search_and_filter(client, world):
    h, pid = world["h"]["admin"], world["pa"]
    r = client.get(f"/api/projects/{pid}", headers=h)
    assert r.status_code == 200 and len(r.json()["developers"]) == 2 and r.json()["manager"]["name"] == "PM One"

    r = client.put(f"/api/projects/{pid}", headers=h, json={"status": "Active", "name": "Alpha"})
    assert r.status_code == 200 and r.json()["status"] == "Active"

    assert client.get("/api/projects?q=alph", headers=h).json()["total"] == 1
    assert client.get("/api/projects?status=Planning", headers=h).json()["total"] == 1  # Project B
    assert client.put(f"/api/projects/{pid}", headers=h, json={"end_date": "2000-01-01"}).status_code == 400

    assert client.delete(f"/api/projects/{pid}", headers=h).status_code == 204
    assert client.get(f"/api/projects/{pid}", headers=h).status_code == 404


def test_project_visibility_is_scoped_by_role(client, world):
    h = world["h"]
    assert client.get("/api/projects", headers=h["admin"]).json()["total"] == 2
    assert [p["name"] for p in client.get("/api/projects", headers=h["pm1"]).json()["items"]] == ["Project A"]
    assert client.get("/api/projects", headers=h["dev1"]).json()["total"] == 1
    assert client.get(f"/api/projects/{world['pb']}", headers=h["pm1"]).status_code == 403
    assert client.get(f"/api/projects/{world['pb']}", headers=h["dev1"]).status_code == 403


# ---------------- Task CRUD & assignment ----------------
def test_task_crud_assignment_and_activity_history(client, world):
    h = world["h"]
    r = new_task(client, world)
    assert r.status_code == 201, r.text
    task = r.json()
    assert task["status"] == "Pending" and task["assignee"]["name"] == "Dev One" and task["is_overdue"] is False

    r = client.put(f"/api/tasks/{task['id']}", headers=h["pm1"], json={"assignee_id": world["ids"]["dev2"], "priority": "Critical", "status": "In Progress"})
    assert r.status_code == 200 and r.json()["assignee"]["name"] == "Dev Two" and r.json()["priority"] == "Critical"

    acts = client.get(f"/api/tasks/{task['id']}/activity", headers=h["pm1"]).json()["items"]
    actions = {a["action"] for a in acts}
    assert {"created", "assignment_changed", "status_changed"} <= actions
    assert all(a["user"]["name"] == "PM One" and a["created_at"] for a in acts)

    assert client.delete(f"/api/tasks/{task['id']}", headers=h["pm1"]).status_code == 204
    assert client.get(f"/api/tasks/{task['id']}", headers=h["admin"]).status_code == 404


def test_cannot_assign_developer_outside_project(client, world):
    r = new_task(client, world, project="pb", assignee="dev1")  # dev1 is not on Project B
    assert r.status_code == 400


# ---------------- Invalid input ----------------
def test_invalid_task_input(client, world):
    h = world["h"]["pm1"]
    base = {"title": "Valid title", "project_id": world["pa"], "due_date": str(date.today())}
    assert client.post("/api/tasks", headers=h, json={**base, "priority": "Urgent"}).status_code == 422
    assert client.post("/api/tasks", headers=h, json={**base, "title": ""}).status_code == 422
    assert client.post("/api/tasks", headers=h, json={**base, "start_date": str(date.today() + timedelta(days=3))}).status_code == 422
    assert client.post("/api/tasks", headers=h, json={**base, "project_id": 99999}).status_code == 404
    assert client.get("/api/tasks?page=0", headers=h).status_code == 422
    assert client.get("/api/tasks?sort_by=password", headers=h).status_code == 422


# ---------------- Unauthorized access (IDOR) ----------------
def test_users_cannot_access_other_users_tasks_by_changing_id(client, world):
    h = world["h"]
    t = new_task(client, world, assignee="dev1").json()
    url = f"/api/tasks/{t['id']}"

    assert client.get(url, headers=h["dev1"]).status_code == 200  # owner
    for who in ("dev2", "pm2"):  # other developer, manager of another project
        assert client.get(url, headers=h[who]).status_code == 403
        assert client.put(url, headers=h[who], json={"title": "hacked"}).status_code == 403
        assert client.patch(f"{url}/status", headers=h[who], json={"status": "In Progress"}).status_code == 403
        assert client.delete(url, headers=h[who]).status_code == 403
        assert client.get(f"{url}/comments", headers=h[who]).status_code == 403
        assert client.post(f"{url}/comments", headers=h[who], json={"content": "hi"}).status_code == 403
        assert client.get(f"{url}/activity", headers=h[who]).status_code == 403
    assert client.get("/api/tasks", headers=h["dev2"]).json()["total"] == 0  # list is scoped too
    # developers can never edit or delete tasks themselves
    assert client.put(url, headers=h["dev1"], json={"title": "mine now"}).status_code == 403
    assert client.delete(url, headers=h["dev1"]).status_code == 403


def test_developer_status_workflow(client, world):
    h = world["h"]
    t = new_task(client, world).json()
    url = f"/api/tasks/{t['id']}/status"
    assert client.patch(url, headers=h["dev1"], json={"status": "In Progress"}).json()["status"] == "In Progress"
    assert client.patch(url, headers=h["dev1"], json={"status": "In Review"}).json()["status"] == "In Review"
    assert client.patch(url, headers=h["dev1"], json={"status": "Completed"}).status_code == 403
    assert client.patch(url, headers=h["pm1"], json={"status": "Completed"}).json()["status"] == "Completed"
    assert client.patch(url, headers=h["dev1"], json={"status": "Pending"}).status_code == 403  # locked once completed


# ---------------- Search / filter / sort / overdue / pagination ----------------
def test_task_search_filter_sort_overdue_and_pagination(client, world):
    h = world["h"]["admin"]
    today = date.today()
    new_task(client, world, title="Alpha task", priority="Low", due_date=str(today + timedelta(days=9)))
    new_task(client, world, title="Beta task", priority="High", start_date=str(today - timedelta(days=10)), due_date=str(today - timedelta(days=2)))
    done = new_task(client, world, title="Gamma done", start_date=str(today - timedelta(days=10)), due_date=str(today - timedelta(days=1))).json()
    client.patch(f"/api/tasks/{done['id']}/status", headers=world["h"]["pm1"], json={"status": "Completed"})

    assert [t["title"] for t in client.get("/api/tasks?q=beta", headers=h).json()["items"]] == ["Beta task"]
    assert client.get("/api/tasks?priority=Low", headers=h).json()["total"] == 1
    assert client.get("/api/tasks?status=Completed", headers=h).json()["total"] == 1
    overdue = client.get("/api/tasks?overdue=true", headers=h).json()
    assert [t["title"] for t in overdue["items"]] == ["Beta task"] and overdue["items"][0]["is_overdue"] is True  # completed tasks are never overdue
    dates = [t["due_date"] for t in client.get("/api/tasks?sort_by=due_date&order=asc", headers=h).json()["items"]]
    assert dates == sorted(dates)
    page = client.get("/api/tasks?page=2&page_size=2", headers=h).json()
    assert page["total"] == 3 and page["pages"] == 2 and len(page["items"]) == 1


# ---------------- Comments ----------------
def test_comment_thread_between_developer_and_manager(client, world):
    h = world["h"]
    t = new_task(client, world).json()
    url = f"/api/tasks/{t['id']}/comments"
    assert client.post(url, headers=h["dev1"], json={"content": "Blocked on API keys"}).status_code == 201
    assert client.post(url, headers=h["pm1"], json={"content": "Keys sent."}).status_code == 201
    assert client.post(url, headers=h["dev1"], json={"content": "   "}).status_code == 422
    items = client.get(url, headers=h["dev1"]).json()["items"]
    assert [c["user"]["name"] for c in items] == ["Dev One", "PM One"]


# ---------------- Dashboard ----------------
def test_dashboard_statistics_come_from_real_records(client, world):
    h, today = world["h"], date.today()
    new_task(client, world, title="Task A")
    new_task(client, world, title="Task B", start_date=str(today - timedelta(days=9)), due_date=str(today - timedelta(days=1)))  # overdue
    c = new_task(client, world, title="Task C").json()
    new_task(client, world, project="pb", assignee="dev2", title="Task D")
    client.patch(f"/api/tasks/{c['id']}/status", headers=h["pm1"], json={"status": "Completed"})

    admin = client.get("/api/dashboard/admin", headers=h["admin"]).json()
    assert (admin["total_projects"], admin["total_tasks"], admin["pending"], admin["completed"], admin["overdue"]) == (2, 4, 3, 1, 1)
    assert admin["completion_percentage"] == 25.0 and admin["total_users"] == 5
    assert sum(x["value"] for x in admin["by_status"]) == 4

    pm = client.get("/api/dashboard/project-manager", headers=h["pm1"]).json()
    assert pm["total_projects"] == 1 and pm["total_tasks"] == 3  # only own project

    dev = client.get("/api/dashboard/developer", headers=h["dev1"]).json()
    assert dev["total_tasks"] == 3 and dev["by_developer"] == []

    assert client.get("/api/dashboard/admin", headers=h["pm1"]).status_code == 403
    assert client.get("/api/dashboard/developer", headers=h["admin"]).status_code == 403


# ---------------- Profile ----------------
def test_profile_password_change(client, world):
    h = world["h"]["dev1"]
    assert client.put("/api/auth/me", headers=h, json={"current_password": "bad", "new_password": "NewPass123"}).status_code == 400
    assert client.put("/api/auth/me", headers=h, json={"current_password": PASSWORD, "new_password": "NewPass123"}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "dev1@t.com", "password": "NewPass123"}).status_code == 200


# ---------------- Filters can never widen access ----------------
def test_query_filters_cannot_bypass_role_scope(client, world):
    h = world["h"]
    mine = new_task(client, world, assignee="dev1").json()
    new_task(client, world, assignee="dev2", title="Other developer task")
    # developer 1 asks for developer 2's tasks / for another project's tasks -> still only their own scope
    assert client.get(f"/api/tasks?assignee_id={world['ids']['dev2']}", headers=h["dev1"]).json()["total"] == 0
    assert client.get(f"/api/tasks?assignee_id={world['ids']['dev1']}", headers=h["dev1"]).json()["total"] == 1
    # manager 2 filters by manager 1's project -> nothing
    assert client.get(f"/api/tasks?project_id={world['pa']}", headers=h["pm2"]).json()["total"] == 0
    assert client.get(f"/api/tasks?project_id={world['pa']}&q=login", headers=h["pm1"]).json()["items"][0]["id"] == mine["id"]
