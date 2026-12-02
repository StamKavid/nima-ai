#!/usr/bin/env bash
# Serve two fictional dossiers from a private, disposable PostgreSQL cluster.
set -euo pipefail
umask 077

if (( EUID == 0 )); then
  printf '%s\n' 'Open Ubuntu WSL as your regular user.' >&2
  exit 2
fi
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
command -v uv >/dev/null || { printf '%s\n' 'uv is required.' >&2; exit 2; }

pg_bin=/usr/lib/postgresql/17/bin
if [[ ! -x "$pg_bin/initdb" ]]; then
  initdb_path=$(command -v initdb) || { printf '%s\n' 'PostgreSQL 17 is required.' >&2; exit 2; }
  pg_bin=$(dirname -- "$initdb_path")
fi
if [[ $("$pg_bin/initdb" --version) != 'initdb (PostgreSQL) 17.'* || ! -x "$pg_bin/pg_ctl" ]]; then
  printf '%s\n' 'PostgreSQL 17 is required.' >&2
  exit 2
fi

for setting in "${!PG@}"; do unset "$setting"; done
unset NIMA_DATABASE_URL NIMA_ARCHIVE_ROOT NIMA_KIMDIS_PILOT_PROXY_URL
scratch=$(mktemp -d /tmp/nima-dossier-uat.XXXXXX)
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
mkdir -m 700 -- "$scratch/socket"
"$pg_bin/initdb" -D "$scratch/db" --username=nima_uat --auth-local=trust \
  --auth-host=reject --no-locale --encoding=UTF8 >/dev/null
"$pg_bin/pg_ctl" -D "$scratch/db" -l "$scratch/postgres.log" \
  -o "-c listen_addresses='' -k $scratch/socket -c unix_socket_permissions=0700" \
  -w start >/dev/null
uv run --frozen python -m tests.buyer_dossier_uat "$scratch" "${1:-8766}"
