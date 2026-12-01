#!/usr/bin/env bash
# Keep the single-user pilot services running in this terminal.
set +x
set -euo pipefail
umask 077

fail() { printf '%s\n' "$1" >&2; exit 1; }
(( EUID != 0 )) || fail 'Open Ubuntu WSL as your regular user.'
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
command -v uv >/dev/null || fail 'uv is required. Run the WSL preflight first.'

pg_bin=/usr/lib/postgresql/17/bin
if [[ ! -x "$pg_bin/initdb" ]]; then
  initdb_path=$(command -v initdb) || fail 'PostgreSQL 17 is required.'
  pg_bin=$(dirname -- "$initdb_path")
fi
[[ $("$pg_bin/initdb" --version) == 'initdb (PostgreSQL) 17.'* && -x "$pg_bin/pg_ctl" ]] ||
  fail 'PostgreSQL 17 is required.'

state=${NIMA_LOCAL_PILOT_STATE:-"$HOME/.local/state/nima-pilot"}
if [[ ! "$state" =~ ^/[a-zA-Z0-9._/-]+$ || "$state" == /mnt/* ||
      "$(realpath -m -- "$state")" != "$state" || "$state" == "$PWD" || "$state" == "$PWD/"* ||
      ${#state} -gt 75 ]]; then
  fail 'Choose a short, absolute Linux state path outside the checkout, without symlinks.'
fi

private_directory() {
  local directory=$1
  if [[ ! -e "$directory" ]]; then mkdir -p -m 700 -- "$directory"; fi
  [[ -d "$directory" && ! -L "$directory" && -O "$directory" &&
     "$(stat -c %a -- "$directory")" == 700 ]] || fail 'Pilot state requires owner-only directories.'
}

private_directory "$state"
exec 9>"$state/launcher.lock"
flock -n 9 || fail 'The pilot launcher is already running.'
for directory in archive prefect socket; do private_directory "$state/$directory"; done

# The pilot has its own local database and Prefect profile.
for setting in "${!PG@}" "${!PREFECT_@}"; do unset "$setting"; done
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
unset NIMA_KIMDIS_PILOT_PROXY_URL
export NIMA_DATABASE_URL="host=$state/socket port=5432 dbname=nima_pilot"
export NIMA_ARCHIVE_ROOT="$state/archive"
export PREFECT_HOME="$state/prefect"
export PREFECT_API_URL=http://127.0.0.1:44200/api
export PREFECT_SERVER_ANALYTICS_ENABLED=false
export PREFECT_SERVER_EPHEMERAL_ENABLED=false
export PREFECT_SERVER_ALLOW_EPHEMERAL_MODE=false
export PREFECT_SERVER_LOGGING_LEVEL=INFO
export PREFECT_RUNNER_POLL_FREQUENCY=5

pilot_python=$(uv run --frozen python -c 'import sys; print(sys.executable)')
# Validate credentials without a request. Capture the proxy value via a private file.
"$pilot_python" - "$state/proxy-url" <<'PY'
import os
import socket
import stat
import sys
import warnings
from getpass import GetPassWarning, getpass
from pathlib import Path
from urllib.parse import quote

from nima.orchestration.pilot_proxy import pilot_client
from nima.storage.workflows import WorkflowError

with socket.socket() as listener:
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        listener.bind(("127.0.0.1", 44200))
    except OSError:
        raise SystemExit("Local port 44200 is already in use.") from None

path = Path(sys.argv[1])
new = not path.exists()
if new:
    warnings.simplefilter("error", GetPassWarning)
    try:
        host, port, user, password = getpass(
            "Paste your Webshare Direct row (host:port:username:password): "
        ).strip().split(":", 3)
    except (ValueError, GetPassWarning, EOFError):
        raise SystemExit("Enter the four fields at the hidden terminal prompt.") from None
    if not host or not port.isascii() or not port.isdecimal() or not user or not password:
        raise SystemExit("The proxy row is missing a field or has an invalid port.")
    url = f"http://{quote(user, safe='')}:{quote(password, safe='')}@{host}:{port}"
else:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600:
        raise SystemExit("The proxy file must be a regular, owner-only file with mode 600.")
    url = path.read_text().rstrip("\n")

os.environ["NIMA_KIMDIS_PILOT_PROXY_URL"] = url
try:
    pilot_client().close()
except WorkflowError:
    raise SystemExit("Invalid proxy URL. Check the host and port.") from None

if new:
    with path.open("x", encoding="utf-8") as file:
        file.write(url + "\n")
PY

pg_owned=
server_pid=
runner_pid=
cleanup() {
  code=$?
  trap - EXIT INT TERM
  if [[ -n "$runner_pid" ]]; then kill "$runner_pid" 2>/dev/null || true; wait "$runner_pid" || true; fi
  if [[ -n "$server_pid" ]]; then kill "$server_pid" 2>/dev/null || true; wait "$server_pid" || true; fi
  if [[ -n "$pg_owned" && -f "$state/postgres/postmaster.pid" ]]; then
    "$pg_bin/pg_ctl" -D "$state/postgres" -m fast -w stop >/dev/null || code=1
  fi
  exit "$code"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
if [[ ! -d "$state/postgres" ]]; then
  "$pg_bin/initdb" -D "$state/postgres" --username="$(id -un)" \
    --auth-local=peer --auth-host=reject --no-locale --encoding=UTF8 >/dev/null
fi
private_directory "$state/postgres"
if "$pg_bin/pg_ctl" -D "$state/postgres" status >/dev/null; then
  fail 'The pilot PostgreSQL cluster is already running.'
fi
pg_owned=1
"$pg_bin/pg_ctl" -D "$state/postgres" -l "$state/postgres.log" \
  -o "-c listen_addresses='' -k $state/socket -c unix_socket_permissions=0700" \
  -w start 9>&- >/dev/null
"$pilot_python" - <<'PY'
import os
import psycopg

with psycopg.connect(os.environ["NIMA_DATABASE_URL"], dbname="postgres", autocommit=True) as db:
    if db.execute("SELECT 1 FROM pg_database WHERE datname='nima_pilot'").fetchone() is None:
        db.execute("CREATE DATABASE nima_pilot")
PY
"$pilot_python" -m nima db migrate
"$pilot_python" -m prefect server start --host 127.0.0.1 --port 44200 \
  9>&- >>"$state/prefect.log" 2>&1 &
server_pid=$!

wait_for_prefect() {
  "$pilot_python" - "$@" <<'PY'
import os
import sys
import time
from datetime import datetime

import httpx

resource, service_name, pid, timeout, log_name, *launch_args = sys.argv[1:]
launched = launch_args[0] if launch_args else ""
since = datetime.fromisoformat(launched) if launched else None
last_result = "no API response"
with httpx.Client(base_url=os.environ["PREFECT_API_URL"], trust_env=False, timeout=1) as client:
    deadline = time.monotonic() + int(timeout)
    while time.monotonic() < deadline:
        try:
            os.kill(int(pid), 0)
        except ProcessLookupError:
            raise SystemExit(f"{service_name} exited during startup. Check {log_name}.") from None
        try:
            response = client.get(resource)
            last_result = f"HTTP {response.status_code}"
            if response.status_code == 200:
                if since is None or datetime.fromisoformat(response.json()["updated"]) >= since:
                    break
                last_result = "registration from an earlier start"
        except httpx.RequestError as error:
            last_result = type(error).__name__
        time.sleep(0.5)
    else:
        raise SystemExit(f"{service_name} timed out ({last_result}). Check {log_name}.")
PY
}
printf '%s\n' 'Waiting for the local Prefect API.'
wait_for_prefect /health 'Prefect API' "$server_pid" 120 prefect.log
IFS= read -r proxy_url < "$state/proxy-url"
launched=$("$pilot_python" -c 'from datetime import UTC, datetime; print(datetime.now(UTC).isoformat())')
NIMA_KIMDIS_PILOT_PROXY_URL="$proxy_url" NIMA_WORKFLOW_EVENTS=stderr \
  "$pilot_python" -m nima.orchestration.runner 9>&- >>"$state/runner.log" 2>&1 &
runner_pid=$!
unset proxy_url
printf '%s\n' 'Prefect API ready. Waiting for the Nima runner to register.'
wait_for_prefect /deployments/name/nima-refresh/local 'Nima refresh registration' \
  "$runner_pid" 60 runner.log "$launched"
wait_for_prefect /deployments/name/nima-kimdis/local 'Nima collector registration' \
  "$runner_pid" 60 runner.log "$launched"
kill -0 "$server_pid" "$runner_pid" 2>/dev/null || fail 'A pilot service stopped during startup.'
printf '%s\n' 'Nima pilot runner ready. This launcher did not enable a schedule.'
printf 'Private state and logs are in %s. Keep this terminal open. Ctrl+C stops the services.\n' "$state"
wait -n "$server_pid" "$runner_pid" || true
fail 'A pilot service stopped. Inspect the private logs.'
