#!/usr/bin/env bash
# Gracefully stops the services started by start.sh (and all of their child processes).
# Only the process groups recorded in .pids/ are touched - unrelated processes are never killed.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_DIR="$ROOT/.pids"

stop_service() {
  local name="$1" file="$PID_DIR/$1.pid" pid
  [[ -f "$file" ]] || { echo "$name: not running (no PID file)"; return 0; }
  pid="$(cat "$file" 2>/dev/null)"
  if [[ ! "$pid" =~ ^[0-9]+$ ]] || ! kill -0 "$pid" 2>/dev/null; then
    echo "$name: already stopped"; rm -f "$file"; return 0
  fi
  # Safety: the recorded PID must still be the group leader we started (guards against PID reuse).
  if [[ "$(ps -o pgid= -p "$pid" 2>/dev/null | tr -d ' ')" != "$pid" ]]; then
    echo "$name: PID $pid is no longer one of our processes - not touching it"; rm -f "$file"; return 0
  fi
  echo "$name: stopping (process group $pid)"
  kill -TERM -- "-$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null
  for _ in $(seq 1 20); do
    kill -0 "$pid" 2>/dev/null || break
    sleep 0.5
  done
  if kill -0 "$pid" 2>/dev/null; then
    echo "$name: still alive after 10s - forcing"; kill -KILL -- "-$pid" 2>/dev/null || kill -KILL "$pid" 2>/dev/null
  fi
  # Wait for the rest of the group (e.g. next's worker processes) to exit.
  for _ in $(seq 1 10); do
    kill -0 -- "-$pid" 2>/dev/null || break
    sleep 0.3
  done
  rm -f "$file"
  echo "$name: stopped"
}

stop_service frontend
stop_service backend
rmdir "$PID_DIR" 2>/dev/null || true
echo "All TaskFlow services stopped."
