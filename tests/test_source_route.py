"""No source request leaves without a route the operator chose, and refusals cost nothing."""

import json
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from nima.__main__ import main
from nima.ingestion.route import RouteError, offline_client, source_client
from nima.orchestration.pipeline import collect_request, prepare_request
from nima.storage.postgres import migrate
from nima.storage.workflows import RequestStore, WorkflowError
from tests.test_collection import QUERY

PROXY, ROUTE = "NIMA_SOURCE_PROXY_URL", "NIMA_SOURCE_ROUTE"


def set_route(monkeypatch: pytest.MonkeyPatch, proxy: str, route: str) -> None:
    monkeypatch.setenv(PROXY, proxy)
    monkeypatch.setenv(ROUTE, route)


@pytest.mark.parametrize(
    ("proxy", "route"),
    [
        ("", ""),
        ("", "direct"),
        ("", "approved-host "),
        ("http://proxy.invalid:8080", "approved-host"),
        ("socks5://proxy.invalid", ""),
        ("http://user:secret@proxy.invalid/path", ""),
        ("http://proxy.invalid:0", ""),
        ("http://proxy .invalid", ""),
        ("not a url", ""),
    ],
)
def test_missing_unknown_or_ambiguous_routes_are_refused(
    monkeypatch: pytest.MonkeyPatch, proxy: str, route: str
) -> None:
    set_route(monkeypatch, proxy, route)
    with pytest.raises(RouteError, match="^source_route_required$") as refused:
        source_client()
    assert "secret" not in repr(refused.value)


def test_a_proxy_replaces_environment_routing(monkeypatch: pytest.MonkeyPatch) -> None:
    set_route(monkeypatch, "http://user:secret@127.0.0.1:1", "")
    with source_client() as client:
        assert client.trust_env is False and client.follow_redirects is False
        with pytest.raises(httpx.ConnectError):
            client.get("https://source.invalid/")


def test_an_approved_host_uses_its_own_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    set_route(monkeypatch, "", "approved-host")
    with source_client() as client:
        assert client.trust_env is True


def test_a_completed_run_cannot_send_a_request() -> None:
    with offline_client() as client, pytest.raises(httpx.ConnectError):
        client.get("https://source.invalid/")


@pytest.mark.parametrize(
    "source",
    [
        ["kimdis", "--from-date", "2026-11-06", "--to-date", "2026-11-06"],
        ["diavgeia", "--organization", "6", "--from-date", "2026-11-06", "--to-date", "2026-11-06"],
        ["diavgeia-decisions", "--ada", "ΑΒΓΔΕ-ΖΗ1"],
        ["gemi", "--gemi-id", "123456789000"],
        ["gemi-afm", "--afm", "094014201"],
    ],
)
def test_every_ingest_command_refuses_before_creating_an_archive(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    source: list[str],
) -> None:
    set_route(monkeypatch, "", "")
    monkeypatch.setenv("NIMA_GEMI_API_KEY", "synthetic")
    monkeypatch.setattr("httpx.Client", lambda **_: pytest.fail("a client was created"))
    archive = tmp_path / "raw"
    assert main(["ingest", *source, "--archive-dir", str(archive)]) == 2
    assert json.loads(capsys.readouterr().out)["failure"] == "source_route_required"
    assert not archive.exists()


def test_a_workflow_without_a_route_is_deferred_and_keeps_its_budget(
    pg_dsn: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    migrate(pg_dsn)
    store, request = RequestStore(pg_dsn), uuid4()
    store.submit(request, QUERY, tmp_path / "raw")
    prepare_request(pg_dsn, request)
    set_route(monkeypatch, "", "")
    with pytest.raises(WorkflowError, match="^source_route_required$") as refused:
        collect_request(pg_dsn, request)
    assert refused.value.retryable is False
    shown = store.show(request)
    assert (shown["status"], shown["failure"]) == ("deferred", "source_route_required")
    assert shown["executions"] == 0 and shown["attempts"] == 0
