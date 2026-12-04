#!/usr/bin/env bash
# Run only synthetic pilot checks with a private PostgreSQL 17 scratch cluster.
set -euo pipefail

if (( EUID == 0 )); then
  printf '%s\n' 'Open Ubuntu WSL as a regular user and rerun this command.' >&2
  exit 2
fi
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
command -v uv >/dev/null || { printf '%s\n' 'Install uv or add it to PATH.' >&2; exit 2; }

pg_bin=/usr/lib/postgresql/17/bin
if [[ ! -x "$pg_bin/initdb" ]]; then
  initdb_path=$(command -v initdb) || {
    printf '%s\n' 'Install PostgreSQL 17 or add its bin directory to PATH.' >&2
    exit 2
  }
  pg_bin=$(dirname -- "$initdb_path")
fi
if [[ $("$pg_bin/initdb" --version) != 'initdb (PostgreSQL) 17.'* ]] ||
   [[ ! -x "$pg_bin/pg_ctl" ]]; then
  printf '%s\n' 'This check requires the PostgreSQL 17 server and command-line tools.' >&2
  exit 2
fi

# Inherited settings must not route test clients to an operator database or proxy.
for setting in "${!PG@}"; do unset "$setting"; done
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
unset NIMA_KIMDIS_PILOT_PROXY_URL PREFECT_API_KEY PYTEST_ADDOPTS

umask 077
scratch=$(mktemp -d /tmp/nima-refresh-check.XXXXXX)
cleanup() {
  result=$?
  trap - EXIT
  if [[ -f "$scratch/db/postmaster.pid" ]] &&
     ! "$pg_bin/pg_ctl" -D "$scratch/db" -m fast -w stop >/dev/null; then
    printf 'Unable to stop the scratch cluster. Its files are at %s\n' "$scratch" >&2
    exit 1
  fi
  rm -rf -- "$scratch"
  exit "$result"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
mkdir -m 700 -- "$scratch/socket" "$scratch/prefect"
"$pg_bin/initdb" -D "$scratch/db" --username=nima_test --auth=trust \
  --no-locale --encoding=UTF8 >/dev/null
"$pg_bin/pg_ctl" -D "$scratch/db" -l "$scratch/postgres.log" \
  -o "-c listen_addresses='' -k $scratch/socket -c unix_socket_permissions=0700" \
  -w start >/dev/null
export NIMA_TEST_DSN="host=$scratch/socket port=5432 dbname=nima_test user=nima_test"
export NIMA_TEST_PRIVATE_SOCKET_DIR="$scratch/socket"
export PREFECT_HOME="$scratch/prefect"

uv run --frozen python - "$scratch/tests" <<'PY'
import os
import sys

import psycopg
import pytest

with psycopg.connect(os.environ["NIMA_TEST_DSN"], dbname="postgres", autocommit=True) as db:
    db.execute("CREATE DATABASE nima_test")

raise SystemExit(pytest.main([
    "-q", "--basetemp", sys.argv[1],
    "tests/test_dependency_graph.py",
    "tests/test_refresh_pilot.py",
    "tests/test_refresh_engine.py::test_pilot_replaces_armed_schedule_on_real_prefect",
    "tests/test_refresh_engine.py::test_real_scheduler_runs_coordinator_without_extra_child_budget",
    "tests/test_refresh_engine.py::test_real_schedule_tick_duplicate_and_runner_restart",
]))
PY
printf '%s\n' 'KIMDIS pilot preflight passed. Source requests: 0.'
