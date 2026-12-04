# TaskFlow - Project & Team Management Platform

Role-based project and task management with **Next.js** (frontend), **FastAPI** (backend), **MongoDB** and **JWT** authentication.

| Role | What they can do |
|---|---|
| **Admin** | Register/manage users, create/edit/delete projects, assign project managers and developers, see every project and task, organisation-wide statistics |
| **Project Manager** | See own projects, create/edit/delete tasks in them, assign tasks to the project's developers, set priority and deadlines, review work (mark *Completed*), comment, manage project developers |
| **Developer** | See assigned tasks, update status (Pending / In Progress / In Review), comment and post progress updates, submit tasks for review, personal statistics |

## Tech stack
Frontend: Next.js 14 (App Router), React 18, HTML5, CSS3, JavaScript (no UI framework; custom reusable components and SVG charts) -
Backend: Python 3.10+, FastAPI, PyMongo, Pydantic v2, PyJWT, bcrypt - Database: MongoDB 6/7 - Tests: pytest (+ mongomock).

## Prerequisites
- Python 3.10+ (with `venv`), Node.js 18+ and npm
- MongoDB 6+ (MongoDB Community + Compass, **or** Docker with the provided `docker-compose.yml`, **or** a free MongoDB Atlas cluster)
- Linux or macOS shell (`bash`). On Windows use WSL2 or Git Bash.

## Quick start
```bash
git clone <your-repo-url> taskflow && cd taskflow

docker compose up -d db          # MongoDB on :27017 (skip if MongoDB is already running locally / use Atlas)

cp .env.example .env             # then set SECRET_KEY:
python3 -c "import secrets; print(secrets.token_urlsafe(48))"    # paste into .env

./start.sh                       # starts backend + frontend and returns when both are healthy
./stop.sh                        # stops everything
```
`start.sh` checks the configuration (`.env`, `SECRET_KEY`, Python/Node versions, free ports, MongoDB connection), creates `backend/.venv`, installs `requirements.txt` and `npm ci` on first run, starts both services in their own process groups (PIDs in `.pids/`, logs in `logs/`) and waits until `/api/health` and the login page respond.
`./start.sh --foreground` keeps the terminal attached (Ctrl+C stops everything). `stop.sh` sends SIGTERM to exactly the process groups it started (then SIGKILL after 10 s), removes the PID files and never touches unrelated processes.

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| API | http://localhost:8000/api |
| Swagger / OpenAPI | http://localhost:8000/docs (ReDoc: `/redoc`, schema: `/openapi.json`) |

### Demo accounts (created automatically on first start when `SEED_DEMO=true`)
| Role | Email | Password |
|---|---|---|
| Admin | admin@taskflow.com | Admin@123 |
| Project Manager | pm@taskflow.com / pm2@taskflow.com | Password123 |
| Developer | dev@taskflow.com / dev2@taskflow.com / dev3@taskflow.com | Password123 |

Public registration (`/register`) always creates a **developer**; only an admin can create other roles. Set `SEED_DEMO=false` to start with an empty database (then create the first admin by inserting a user or using `python -m app.seed` on a fresh DB).

## Environment variables (`.env`)
| Variable | Purpose | Default |
|---|---|---|
| `MONGODB_URL` | MongoDB URI (same as in Compass) | `mongodb://localhost:27017` |
| `MONGODB_DB` | Database name | `taskflow` |
| `SECRET_KEY` | JWT signing key (**required**, `start.sh` rejects the placeholder) | - |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime | `60` |
| `BACKEND_PORT` / `FRONTEND_PORT` | Ports used by `start.sh` | `8000` / `3000` |
| `NEXT_PUBLIC_API_URL` | API URL used by the browser | `http://localhost:8000/api` |
| `CORS_ORIGINS` | Allowed browser origins (comma separated) | `http://localhost:3000,http://127.0.0.1:3000` |
| `SEED_DEMO` | Seed demo data if the DB is empty | `true` |
| `FRONTEND_MODE` | `dev` (next dev) or `prod` (next build + start) | `dev` |

Collections, indexes and validation rules are created automatically when the backend starts.

### Using MongoDB Compass
In Compass click **Add new connection**, paste the same URI as `MONGODB_URL` (e.g. `mongodb://localhost:27017`) and connect. After the first `./start.sh` a **`taskflow`** database appears with the collections `users`, `projects`, `tasks`, `comments`, `activity_logs` and `counters`. Press *Refresh* if it does not show up. For Atlas, copy the connection string from *Connect > Drivers* into `MONGODB_URL`.

## Running the tests
```bash
cd backend
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python -m pytest -v
```
17 automated tests run against an isolated in-memory MongoDB test double (mongomock) (no MongoDB server needed) and cover: registration/login, invalid input, forged/missing JWTs, role-based authorization, project CRUD/search/filter, task CRUD, assignment rules, activity history, **IDOR / unauthorized access by changing IDs**, developer status workflow, search/filter/sort/overdue/pagination, comments, dashboard numbers vs. real records, and password change. Latest result: [`docs/test-results.txt`](docs/test-results.txt) (17 passed).

## Security design
- Passwords hashed with **bcrypt**; JWT (HS256) with expiry; inactive users are rejected on every request.
- **Backend RBAC** via FastAPI dependencies (`require_roles`) plus object-level checks in `app/access.py`; the frontend only mirrors these rules.
  - Task lists are scoped in SQL (`task_scope`): admin = all, PM = tasks of projects they manage, developer = tasks assigned to them.
  - Fetching/modifying/commenting on a task you cannot access returns **403**, even if you guess its ID. Developers can never edit/delete tasks and can't mark them *Completed*; only the project's own manager (or an admin) can modify its tasks.
  - Assignees must be active developers that belong to the task's project.
- Pydantic validation on every request/response, password policy (8-64 chars, letter + number), date-order checks.
- Centralised exception handlers (`app/exceptions.py`) return a uniform `{"detail": ..., "errors": [...]}`; unexpected errors never leak stack traces.
- Frontend route protection: the `(app)` layout redirects to `/login` without a valid session, and `RoleGate` guards admin-only pages (client-side convenience; the API is the real enforcement).

## REST API overview (`/api`, full docs in Swagger)
| Group | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/token` (Swagger form), `GET/PUT /auth/me` |
| Users (admin) | `GET/POST /users`, `GET/PUT/DELETE /users/{id}`, `GET /users/developers`, `GET /users/managers` |
| Projects | `GET /projects?q=&status=&page=&page_size=`, `POST` (admin), `GET /{id}`, `PUT /{id}` (admin), `PUT /{id}/developers` (admin/manager), `DELETE /{id}` (admin) |
| Tasks | `GET /tasks?q=&status=&priority=&project_id=&assignee_id=&overdue=&sort_by=due_date&order=asc`, `POST`, `GET/PUT/DELETE /{id}`, `PATCH /{id}/status` |
| Comments / activity | `GET/POST /tasks/{id}/comments`, `GET /tasks/{id}/activity`, `GET /activity` |
| Dashboards | `GET /dashboard/admin`, `/dashboard/project-manager`, `/dashboard/developer` |

Status codes: 200/201/204 success, 400 business-rule violation, 401 bad/missing token, 403 forbidden, 404 not found, 409 conflict (duplicate email, user has related data), 422 validation. All listing endpoints are paginated: `{items, total, page, page_size, pages}`.

## Database design (MongoDB)
Five collections plus a `counters` collection that provides auto-increment integer ids (so URLs stay `/tasks/12` and the API is easy to test). References are stored as ids; one-to-many "lists" that are always read together are embedded.

```
users          { _id, name, email (unique), password_hash, role, is_active, created_at }
projects       { _id, name, description, status, start_date, end_date, manager_id -> users,
                 developer_ids: [users._id]   <- embedded many-to-many, created_at, updated_at }
tasks          { _id, title, description, project_id -> projects, assignee_id -> users|null, created_by_id -> users,
                 priority, status, start_date, due_date, created_at, updated_at }
comments       { _id, task_id -> tasks, user_id -> users, content, created_at }
activity_logs  { _id, task_id -> tasks, user_id -> users, action, details, created_at }
```
Dates are stored as ISO strings (`YYYY-MM-DD`, sortable and comparable); timestamps as UTC `datetime`.
**Validation rules:** `$jsonSchema` validators on `users`, `projects`, `tasks`, `comments`, `activity_logs` (required fields, enum values for role/status/priority) are applied at startup, in addition to the Pydantic validation in the API.
**Referential integrity** is enforced by the application: deleting a project deletes its tasks, comments and activity; a user with related records cannot be hard-deleted (409) - deactivate instead.

### Indexing decisions
| Index | Why |
|---|---|
| `users.email` UNIQUE | login lookup and duplicate prevention |
| `users.role` | user list filtered by role; developer/manager pickers |
| `projects.manager_id`, `projects.status`, `projects.name` | manager-scoped project lists, status filter, name search |
| `projects.developer_ids` (multikey) | "projects of this developer" and membership checks |
| `tasks (project_id, status)` | project progress counts and per-project task lists |
| `tasks (assignee_id, status)` | developer's task list and personal dashboard |
| `tasks.due_date` | sort by due date, overdue and upcoming-deadline queries |
| `tasks.priority`, `tasks.title` | priority filter, title search |
| `comments (task_id, created_at)` | ordered comment thread per task |
| `activity_logs (task_id, created_at desc)`, `(user_id)` | task history timeline, per-user audit |

Query efficiency: related users/projects for a whole page are fetched with a single `$in` query (no N+1); project task counts and all dashboard figures come from `$group` aggregations, so every number is computed from live documents.

## Project structure
```
backend/app/   main.py config.py db.py models.py schemas.py security.py deps.py access.py builders.py
               exceptions.py pagination.py seed.py routers/{auth,users,projects,tasks,comments,dashboard}.py
backend/tests/ conftest.py test_api.py        backend/requirements.txt (pinned)
frontend/      app/ (login, register, (app)/dashboard|users|projects|tasks|profile)  components/  lib/
               package.json + package-lock.json
start.sh  stop.sh  docker-compose.yml  .env.example  docs/
```

## Submission checklist
- [x] Frontend + backend source, collection design (above), `.env.example`, `requirements.txt`, `package.json` + lockfile, `start.sh`/`stop.sh`, Swagger at `/docs`, tests + results (`docs/test-results.txt`)
- [ ] Push to GitHub and add the repository link here
- [ ] Add screenshots to `docs/screenshots/` (checklist in that folder)
- [ ] Record the short demo video (suggested flow: admin creates user + project -> PM creates/assigns task -> developer updates status/comments -> PM completes -> dashboards -> try opening another user's task URL to show the 403)

## Troubleshooting
- *Cannot connect to MongoDB* -> make sure MongoDB is running (Compass must be able to connect with the same URI), or `docker compose up -d db`, or fix `MONGODB_URL`.
- *Port in use* -> change `BACKEND_PORT` / `FRONTEND_PORT` (and `NEXT_PUBLIC_API_URL`, `CORS_ORIGINS`) in `.env`.
- Logs: `logs/backend.log`, `logs/frontend.log`.
