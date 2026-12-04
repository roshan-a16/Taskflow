#!/usr/bin/env bash
# Starts the FastAPI backend and the Next.js frontend, then returns while both keep running.
#   ./start.sh                # start in the background (stop with ./stop.sh)
#   ./start.sh --foreground   # stay attached; Ctrl+C stops everything
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
PID_DIR="$ROOT/.pids"; LOG_DIR="$ROOT/logs"; VENV="$ROOT/backend/.venv"
mkdir -p "$PID_DIR" "$LOG_DIR"
FOREGROUND=0; [[ "${1:-}" == "--foreground" || "${1:-}" == "-f" ]] && FOREGROUND=1

red()   { printf '\033[31m%s\033[0m\n' "$*" >&2; }
green() { printf '\033[32m%s\033[0m\n' "$*"; }
info()  { printf '==> %s\n' "$*"; }
die()   { red "ERROR: $*"; exit 1; }

# ---------- configuration checks ----------
[[ -f .env ]] || { cp .env.example .env; red "No .env found - created one from .env.example. Edit SECRET_KEY, then re-run ./start.sh"; exit 1; }
set -a; . ./.env; set +a
BACKEND_PORT="${BACKEND_PORT:-8000}"; FRONTEND_PORT="${FRONTEND_PORT:-3000}"; FRONTEND_MODE="${FRONTEND_MODE:-dev}"
export PORT="$FRONTEND_PORT" FRONTEND_PORT NEXT_PUBLIC_API_URL="${NEXT_PUBLIC_API_URL:-http://localhost:${BACKEND_PORT}/api}"

[[ -n "${SECRET_KEY:-}" && "${SECRET_KEY}" != change-me* ]] || die "SECRET_KEY in .env is missing or still the placeholder. Generate one: python3 -c \"import secrets; print(secrets.token_urlsafe(48))\""
[[ -n "${MONGODB_URL:-}" ]] || die "MONGODB_URL is not set in .env (e.g. mongodb://localhost:27017)"
command -v python3 >/dev/null || die "python3 (3.10+) is required"
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' || die "Python 3.10 or newer is required"
command -v node >/dev/null && command -v npm >/dev/null || die "Node.js 18+ and npm are required"
NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]')"; [[ "$NODE_MAJOR" -ge 18 ]] || die "Node.js 18+ is required (found $(node -v))"

is_running() { [[ -f "$1" ]] && kill -0 "$(cat "$1")" 2>/dev/null; }
port_busy()  { python3 - "$1" <<'PY'
import socket, sys
s = socket.socket(); s.settimeout(0.5)
sys.exit(0 if s.connect_ex(("127.0.0.1", int(sys.argv[1]))) == 0 else 1)
PY
}
if is_running "$PID_DIR/backend.pid" || is_running "$PID_DIR/frontend.pid"; then
  die "TaskFlow is already running (see .pids/). Run ./stop.sh first."
fi
rm -f "$PID_DIR"/*.pid
port_busy "$BACKEND_PORT"  && die "Port $BACKEND_PORT is already in use. Change BACKEND_PORT in .env"
port_busy "$FRONTEND_PORT" && die "Port $FRONTEND_PORT is already in use. Change FRONTEND_PORT in .env"

# ---------- dependencies ----------
if [[ ! -x "$VENV/bin/python" ]]; then info "Creating Python virtual environment"; python3 -m venv "$VENV"; fi
REQ_HASH="$(python3 -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' backend/requirements.txt)"
if [[ "$(cat "$VENV/.req-hash" 2>/dev/null || true)" != "$REQ_HASH" ]]; then
  info "Installing backend dependencies"
  "$VENV/bin/pip" install --quiet --disable-pip-version-check -r backend/requirements.txt
  echo "$REQ_HASH" > "$VENV/.req-hash"
fi
if [[ ! -d frontend/node_modules ]]; then info "Installing frontend dependencies (npm ci)"; (cd frontend && npm ci --no-audit --no-fund); fi

info "Checking MongoDB connection"
(cd backend && "$VENV/bin/python" - <<'PY') || die "Cannot connect to MongoDB at MONGODB_URL. Start MongoDB (the same URL you use in Compass) or run: docker compose up -d db"
from app.db import client
client.admin.command("ping")
PY

# ---------- start services ----------
# Launch a service in its own session/process group (group id == recorded PID) so stop.sh can stop the whole tree.
spawn() {  # name workdir command...
  local name="$1" dir="$2"; shift 2
  python3 - "$PID_DIR/$name.pid" "$LOG_DIR/$name.log" "$dir" "$@" <<'PY'
import subprocess, sys
pidfile, logfile, cwd, *cmd = sys.argv[1:]
log = open(logfile, "ab")
p = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
open(pidfile, "w").write(str(p.pid))
PY
}

info "Starting backend on port $BACKEND_PORT"
spawn backend "$ROOT/backend" "$VENV/bin/python" -m uvicorn app.main:app --host 0.0.0.0 --port "$BACKEND_PORT"

if [[ "$FRONTEND_MODE" == "prod" ]]; then
  info "Building frontend (production)"; (cd frontend && npm run build >"$LOG_DIR/frontend-build.log" 2>&1) || die "Frontend build failed - see logs/frontend-build.log"
  FRONT_SCRIPT=start
else
  FRONT_SCRIPT=dev
fi
info "Starting frontend on port $FRONTEND_PORT ($FRONTEND_MODE mode)"
spawn frontend "$ROOT/frontend" npm run "$FRONT_SCRIPT"

wait_for() {  # name url pidfile
  for _ in $(seq 1 90); do
    is_running "$3" || { red "$1 exited early. Last log lines:"; tail -n 15 "$LOG_DIR/$1.log" >&2; "$ROOT/stop.sh" >/dev/null 2>&1 || true; exit 1; }
    python3 - "$2" <<'PY' && return 0
import sys, urllib.request
try: urllib.request.urlopen(sys.argv[1], timeout=2); sys.exit(0)
except Exception: sys.exit(1)
PY
    sleep 1
  done
  red "$1 did not become ready in time (see logs/$1.log)"; "$ROOT/stop.sh" >/dev/null 2>&1 || true; exit 1
}
wait_for backend  "http://127.0.0.1:${BACKEND_PORT}/api/health" "$PID_DIR/backend.pid"
wait_for frontend "http://127.0.0.1:${FRONTEND_PORT}/login"     "$PID_DIR/frontend.pid"

green "TaskFlow is running"
echo "  Frontend : http://localhost:${FRONTEND_PORT}"
echo "  API      : http://localhost:${BACKEND_PORT}/api"
echo "  Swagger  : http://localhost:${BACKEND_PORT}/docs"
echo "  Logs     : $LOG_DIR/   |   Stop with ./stop.sh"

if [[ $FOREGROUND -eq 1 ]]; then
  trap '"$ROOT/stop.sh"; exit 0' INT TERM
  while is_running "$PID_DIR/backend.pid" && is_running "$PID_DIR/frontend.pid"; do sleep 2; done
  red "A service stopped unexpectedly - shutting down"; "$ROOT/stop.sh"; exit 1
fi
