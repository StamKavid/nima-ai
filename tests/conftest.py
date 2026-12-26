"""Database tests create only their own disposable databases on local PostgreSQL."""

import os
import stat
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo


def _private_test_socket(host: object) -> bool:
    if not isinstance(host, str) or host != os.environ.get("NIMA_TEST_PRIVATE_SOCKET_DIR"):
        return False
    directory = Path(host)
    if not directory.is_absolute() or directory.is_symlink():
        return False
    try:
        info = directory.stat()
    except OSError:
        return False
    return (
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700
    )


@pytest.fixture(autouse=True)
def _approved_route(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests replace the HTTP client, so state a route here; test_source_route.py clears it."""
    monkeypatch.delenv("NIMA_SOURCE_PROXY_URL", raising=False)
    monkeypatch.setenv("NIMA_SOURCE_ROUTE", "approved-host")


@pytest.fixture
def pg_dsn() -> Iterator[str]:
    dsn = os.environ.get("NIMA_TEST_DSN", "")
    config = conninfo_to_dict(dsn)
    host = config.get("host", "")
    local = host in {"127.0.0.1", "localhost", "::1"} or _private_test_socket(host)
    if not local or config.get("dbname") != "nima_test":
        pytest.fail("Set NIMA_TEST_DSN to a disposable local database named nima_test")
    database = f"nima_test_{uuid4().hex}"
    with psycopg.connect(dsn, autocommit=True, connect_timeout=5) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))
        try:
            yield make_conninfo(dsn, dbname=database)
        finally:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(database)))
