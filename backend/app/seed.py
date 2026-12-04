"""Demo data. Runs automatically when SEED_DEMO=true and the DB has no users (or: python -m app.seed)."""
from datetime import date, timedelta

from app.db import apply_validators, db, ensure_indexes, insert, utcnow
from app.security import hash_password

DEMO_PASSWORD = "Password123"


def seed_demo() -> None:
    if db.users.count_documents({}):
        return

    def user(name, email, role):
        return insert("users", {"name": name, "email": email, "role": role, "is_active": True, "created_at": utcnow(),
                                "password_hash": hash_password("Admin@123" if role == "admin" else DEMO_PASSWORD)})

    user("Ava Admin", "admin@taskflow.com", "admin")
    pm1, pm2 = user("Priya Manager", "pm@taskflow.com", "project_manager"), user("Marcus Lead", "pm2@taskflow.com", "project_manager")
    d1, d2, d3 = user("Dev One", "dev@taskflow.com", "developer"), user("Dev Two", "dev2@taskflow.com", "developer"), user("Dev Three", "dev3@taskflow.com", "developer")

    t = date.today()
    iso = lambda n: (t + timedelta(days=n)).isoformat()

    def project(name, desc, status, s, e, mgr, devs):
        now = utcnow()
        return insert("projects", {"name": name, "description": desc, "status": status, "start_date": iso(s), "end_date": iso(e),
                                   "manager_id": mgr["_id"], "developer_ids": [d["_id"] for d in devs], "created_at": now, "updated_at": now})

    p1 = project("Customer Portal Revamp", "Rebuild the customer self-service portal.", "Active", -30, 60, pm1, [d1, d2])
    p2 = project("Mobile Banking App", "Cross-platform mobile app for retail banking.", "Planning", -5, 120, pm2, [d2, d3])
    p3 = project("Data Migration", "Move legacy data to MongoDB.", "On Hold", -60, 20, pm1, [d1, d3])
    mgr = {p1["_id"]: pm1, p2["_id"]: pm2, p3["_id"]: pm1}

    rows = [
        (p1, d1, "Design login screen", "High", "Completed", -20, -10), (p1, d1, "Implement JWT refresh flow", "Critical", "In Progress", -10, 5),
        (p1, d2, "Build dashboard charts", "Medium", "In Review", -7, 3), (p1, d2, "Fix pagination bug", "Low", "Pending", -3, -2),
        (p1, d1, "Write API documentation", "Low", "Pending", 0, 12), (p2, d2, "Set up Flutter project", "High", "Completed", -4, 0),
        (p2, d3, "Biometric authentication", "Critical", "In Progress", -2, 14), (p2, d3, "Account statements screen", "Medium", "Pending", 0, 25),
        (p3, d1, "Map legacy schema", "High", "In Progress", -15, -1), (p3, d3, "Validate migrated records", "Medium", "Pending", -5, 8),
        (p3, d3, "Write rollback plan", "High", "Completed", -30, -20),
    ]
    tasks = []
    for proj, dev, title, prio, st, s, d in rows:
        now = utcnow()
        task = insert("tasks", {"title": title, "description": f"{title} for {proj['name']}.", "project_id": proj["_id"],
                                "assignee_id": dev["_id"], "created_by_id": mgr[proj["_id"]]["_id"], "priority": prio, "status": st,
                                "start_date": iso(s), "due_date": iso(d), "created_at": now, "updated_at": now})
        log = lambda uid, action, details: insert("activity_logs", {"task_id": task["_id"], "user_id": uid, "action": action, "details": details, "created_at": utcnow()})
        log(mgr[proj["_id"]]["_id"], "created", f"Task created and assigned to {dev['name']}")
        if st != "Pending":
            log(dev["_id"], "status_changed", f"Status changed from Pending to {st}")
        tasks.append(task)
    insert("comments", {"task_id": tasks[1]["_id"], "user_id": d1["_id"], "content": "Token rotation is working locally, writing tests now.", "created_at": utcnow()})
    insert("comments", {"task_id": tasks[1]["_id"], "user_id": pm1["_id"], "content": "Great. Please also cover the expired-token case.", "created_at": utcnow()})


if __name__ == "__main__":
    apply_validators()
    ensure_indexes()
    seed_demo()
    print("Seed complete.")
