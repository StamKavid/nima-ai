"""The finite pilot has a distinct intent and an auditable request ceiling."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast
from uuid import uuid4

import pytest

from nima.orchestration.refresh import Policy, business_date
from nima.storage.postgres import migrate
from nima.storage.refresh import RefreshStore
from nima.storage.workflows import RequestStore, WorkflowError


def test_pilot_pins_calendar_and_child_limits(pg_dsn: str, tmp_path: Path) -> None:
    migrate(pg_dsn)
    store = RefreshStore(pg_dsn)
    day = business_date(datetime.now(UTC))
    start = day - timedelta(days=1)
    root = tmp_path / "raw"
    pilot = uuid4()

    with pytest.raises(ValueError):
        Policy(start, ("21", "22"), root, pilot=True)
    store.create(pilot, Policy(start, ("21",), root, pilot=True))
    with pytest.raises(WorkflowError, match="policy_conflict"):
        store.create(pilot, Policy(start, ("21",), root))
    assert store.plan(pilot, start)["query_dates"] == []
    assert [
        len(cast(list[str], store.plan(pilot, start + timedelta(days=offset))["query_dates"]))
        for offset in range(1, 9)
    ] == [1, 2, 3, 4, 5, 6, 7, 0]
    with store.lease(pilot) as session:
        session.state("enabled")
        cycle = session.cycle(day)
        assert cycle is not None
        (child,) = session.children(cycle)
    _, limits, _ = RequestStore(pg_dsn).options(child.request)
    assert (limits.max_pages, limits.max_attempts) == (2, 1)


def test_pilot_restart_cannot_repeat_incomplete_collection(pg_dsn: str, tmp_path: Path) -> None:
    import httpx

    from nima.ingestion.collector import RunError
    from nima.ingestion.resume import resume
    from nima.ingestion.transport import CollectionStopped
    from nima.orchestration.pipeline import prepare_request

    migrate(pg_dsn)
    store = RefreshStore(pg_dsn)
    day = business_date(datetime.now(UTC))
    pilot = uuid4()
    store.create(pilot, Policy(day - timedelta(days=1), ("21",), tmp_path, pilot=True))
    with store.lease(pilot) as session:
        session.state("enabled")
        cycle = session.cycle(day)
        assert cycle is not None
        (child,) = session.children(cycle)
        session.dispatch_state(child.request, "accepted")

    from uuid import UUID

    run = UUID(str(prepare_request(pg_dsn, child.request)["run_id"]))
    requests = RequestStore(pg_dsn)
    with (
        httpx.Client(
            transport=httpx.MockTransport(lambda _: pytest.fail("unexpected request"))
        ) as client,
        pytest.raises(RunError, match="pilot_guard_required"),
    ):
        resume(pg_dsn, run, client=client)
    with requests.source_lease(child.request) as guard:
        guard.start_execution()
        guard.reserve_attempt()
        guard.reserve_attempt()
        with pytest.raises(CollectionStopped, match="pilot_child_budget"):
            guard.reserve_attempt()
    with (
        requests.source_lease(child.request) as guard,
        pytest.raises(WorkflowError, match="pilot_execution_limit"),
    ):
        guard.start_execution()
    assert requests.show(child.request)["attempts"] == 2


def test_policy_budget_is_shared_across_children(pg_dsn: str, tmp_path: Path) -> None:
    from nima.ingestion.transport import CollectionStopped

    migrate(pg_dsn)
    store = RefreshStore(pg_dsn)
    day = business_date(datetime.now(UTC))
    policy = uuid4()
    store.create(policy, Policy(day - timedelta(days=2), ("21",), tmp_path, pilot=True))
    with store.lease(policy) as session:
        session.state("enabled")
        cycle = session.cycle(day)
        assert cycle is not None
        previous, next_child = session.children(cycle)
        session.dispatch_state(next_child.request, "accepted")
        # Seed historical spend one below the policy ceiling to exercise the aggregate check.
        session.connection.execute(
            "UPDATE nima.workflow_requests SET attempts=55,status='complete' WHERE request_id=%s",
            (previous.request,),
        )
    with RequestStore(pg_dsn).source_lease(next_child.request) as guard:
        guard.start_execution()
        guard.reserve_attempt()
        with pytest.raises(CollectionStopped, match="pilot_budget"):
            guard.reserve_attempt()


def test_finite_schedule_keeps_athens_time_across_dst(tmp_path: Path) -> None:
    from datetime import date

    from prefect.client.schemas.schedules import RRuleSchedule

    from nima.orchestration.refresh_control import refresh_schedule

    start = date(2026, 10, 21)
    schedule = refresh_schedule(Policy(start, ("21",), tmp_path, pilot=True))
    assert isinstance(schedule, RRuleSchedule)
    ticks = list(schedule.to_rrule())
    assert [stamp.date() for stamp in ticks] == [
        start + timedelta(days=offset) for offset in range(1, 8)
    ]
    assert {stamp.hour for stamp in ticks} == {4}
    assert len({stamp.utcoffset() for stamp in ticks}) == 2


def test_pilot_sequential_completion_and_cutoff(
    pg_dsn: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json
    from contextlib import nullcontext

    import httpx

    from nima.dataops.refresh_health import assess
    from nima.dataops.refresh_health_store import read_snapshot
    from nima.orchestration import pipeline
    from nima.orchestration.refresh_pilot import run_day
    from nima.storage.refresh_progress import show
    from tests.test_collection import Clock, body

    migrate(pg_dsn)
    store = RefreshStore(pg_dsn)
    day = business_date(datetime.now(UTC))
    start = day - timedelta(days=7)
    policy = uuid4()
    store.create(policy, Policy(start, ("21",), tmp_path, pilot=True))
    queries = []

    def respond(req: httpx.Request) -> httpx.Response:
        assert req.url.scheme == "https"
        queries.append(json.loads(req.content))
        return httpx.Response(200, content=body(total=0))

    monkeypatch.setattr(pipeline, "SystemClock", Clock)
    with (
        httpx.Client(transport=httpx.MockTransport(respond)) as client,
        store.lease(policy) as session,
    ):
        monkeypatch.setattr(pipeline, "pilot_client", lambda: nullcontext(client))
        session.state("enabled")
        for offset in range(1, 7):
            session.connection.execute(
                "INSERT INTO nima.refresh_cycles "
                "(cycle_id,policy_id,business_date,query_dates,completed_at) "
                "VALUES (%s,%s,%s,%s,clock_timestamp())",
                (uuid4(), policy, start + timedelta(days=offset), [start]),
            )
        run_day(session, day)
        assert not session.enabled()
        assert session.open_cycle() is None
        with pytest.raises(WorkflowError, match="policy_paused"):
            session.cycle(day + timedelta(days=1))
    assert [q["dateFrom"] for q in queries] == [
        str(start + timedelta(days=offset)) for offset in range(7)
    ]
    assert show(store, policy, day)["state"] == "paused"
    health = assess(
        read_snapshot(pg_dsn, policy), max_tick_age_hours=24, max_observation_age_hours=24
    )
    report = json.loads(health.body)
    assert report["status"] == "checks_passed"
    assert report["pilot"] == {
        "last_business_date": day.isoformat(),
        "finished": True,
        "attempts_reserved": 7,
        "max_attempts": 56,
        "max_attempts_per_window": 2,
    }


def test_pilot_stops_on_failed_proxy_without_direct_fallback(
    pg_dsn: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import socket
    from concurrent.futures import ThreadPoolExecutor

    from nima.orchestration import pipeline
    from nima.orchestration.refresh_pilot import run_day
    from tests.test_collection import Clock

    migrate(pg_dsn)
    store = RefreshStore(pg_dsn)
    day = business_date(datetime.now(UTC))
    start = day - timedelta(days=2)
    policy = uuid4()
    store.create(policy, Policy(start, ("21",), tmp_path, pilot=True))
    monkeypatch.setattr(pipeline, "SystemClock", Clock)
    original_connect = socket.create_connection
    with socket.create_server(("127.0.0.1", 0)) as server:
        address = server.getsockname()
        server.settimeout(5)
        attempts = []

        def guard_connect(endpoint: tuple[str, int], *args: Any, **kwargs: Any) -> socket.socket:
            attempts.append(endpoint)
            assert endpoint == address
            return original_connect(endpoint, *args, **kwargs)

        def reject_connect() -> bytes:
            client, _ = server.accept()
            with client:
                client.settimeout(5)
                request = client.makefile("rb").readline()
                client.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
                return request

        monkeypatch.setattr(socket, "create_connection", guard_connect)
        monkeypatch.setenv("NIMA_KIMDIS_PILOT_PROXY_URL", f"http://{address[0]}:{address[1]}")
        monkeypatch.setenv("NO_PROXY", "*")
        monkeypatch.setenv("HTTPS_PROXY", "http://127.0.0.1:1")
        with ThreadPoolExecutor() as pool, store.lease(policy) as session:
            received = pool.submit(reject_connect)
            session.state("enabled")
            session.connection.execute(
                "INSERT INTO nima.refresh_cycles "
                "(cycle_id,policy_id,business_date,query_dates,completed_at) "
                "VALUES (%s,%s,%s,%s,clock_timestamp())",
                (uuid4(), policy, start + timedelta(days=1), [start]),
            )
            with pytest.raises(WorkflowError, match="retry_exhausted") as failure:
                run_day(session, day)
            assert not failure.value.retryable
            assert received.result().startswith(b"CONNECT ")
            assert attempts == [address]
            assert not session.enabled()
            assert session.connection.execute(
                "SELECT attempts,status FROM nima.workflow_requests ORDER BY attempts DESC"
            ).fetchall() == [(1, "partial"), (0, "queued")]


def test_pilot_refuses_to_catch_up_after_missed_day(pg_dsn: str, tmp_path: Path) -> None:
    from nima.orchestration.refresh_pilot import run_day

    migrate(pg_dsn)
    store = RefreshStore(pg_dsn)
    day = business_date(datetime.now(UTC))
    policy = uuid4()
    store.create(policy, Policy(day - timedelta(days=2), ("21",), tmp_path, pilot=True))
    with store.lease(policy) as session:
        session.state("enabled")
        with pytest.raises(WorkflowError, match="pilot_gap"):
            run_day(session, day)
        assert not session.enabled()
        assert session.open_cycle() is None
