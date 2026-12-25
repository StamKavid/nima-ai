"""Immutable refresh intent; session locks serialize planning, dispatch and pause."""

import hashlib
import json
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from typing import cast
from uuid import UUID, uuid4, uuid5

from psycopg.types.json import Jsonb

from nima.ingestion.config import CONNECTOR_VERSION, PILOT_LIMITS, PILOT_VERSION, Query
from nima.intent import IntentError, RefreshIntent, refresh_intent
from nima.refresh import CRON, RECENT_DAYS, TIMEZONE, VERSION, Policy, pilot_dates, select_dates
from nima.storage.postgres import NORMALIZER_VERSION, Connection
from nima.storage.refresh_lifecycle import policy_links, retirement
from nima.storage.refresh_lock import policy_session
from nima.storage.workflows import RequestStore, WorkflowError, _db


def _policy(saved: RefreshIntent) -> Policy:
    return Policy(
        saved.start,
        saved.buyers,
        saved.root,
        pilot=saved.format_version == PILOT_VERSION,
        hour=saved.hour,
    )


def policy_parameters(policy: Policy) -> dict[str, object]:
    """Build the installed profile without altering saved policy identities."""
    return {
        "version": PILOT_VERSION if policy.pilot else VERSION,
        "start_date": policy.start.isoformat(),
        "buyers": list(policy.buyers),
        "archive_root": str(policy.root),
        "connector_version": CONNECTOR_VERSION,
        "normalizer_version": NORMALIZER_VERSION,
        "cron": policy.cron if policy.pilot else CRON,
        "timezone": TIMEZONE,
        "overlap": RECENT_DAYS,
        "lag": 1,
        "child_cap": 14,
    }


def execution_failure(saved: RefreshIntent) -> str | None:
    """Why the installed processing and schedule must not execute a saved policy, if at all."""
    pilot = saved.format_version == PILOT_VERSION
    return saved.failure(
        CONNECTOR_VERSION,
        NORMALIZER_VERSION,
        PILOT_VERSION if pilot else VERSION,
        saved.cron if pilot else CRON,
        TIMEZONE,
    )


def configuration_digest(value: dict[str, object]) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


# Gaps use known successful days, not a series expanding every date of an outage.
MISSING_DATES_SQL = """WITH done AS (
    SELECT DISTINCT query_date d FROM nima.refresh_windows
    WHERE policy_id=%s AND completed_at IS NOT NULL AND query_date BETWEEN %s AND %s
), boundaries AS (SELECT %s::date-1 d UNION SELECT d FROM done),
gaps AS (SELECT d+1 first, coalesce(lead(d) OVER (ORDER BY d),%s::date+1)-1 last
    FROM boundaries)
SELECT first+n FROM gaps CROSS JOIN generate_series(0,6) n
WHERE first+n<=last ORDER BY 1 LIMIT 7
"""


def missing_dates(
    connection: Connection, policy_id: UUID, start: date, end: date
) -> tuple[date, ...]:
    if end < start:
        return ()
    rows = connection.execute(
        MISSING_DATES_SQL,
        (policy_id, start, end, start, end),
    ).fetchall()
    return tuple(cast(date, row[0]) for row in rows)


@dataclass(frozen=True)
class Cycle:
    cycle_id: UUID
    day: date
    dates: tuple[date, ...]


@dataclass(frozen=True)
class Child:
    day: date
    request: UUID
    state: str
    complete: bool


class RefreshStore:
    def __init__(self, dsn: str):
        self.dsn = dsn

    def create(self, policy_id: UUID, policy: Policy) -> None:
        value = policy_parameters(policy)
        with _db(self.dsn) as connection, connection.transaction():
            inserted = connection.execute(
                "INSERT INTO nima.refresh_policies "
                "(policy_id,configuration,configuration_sha256,start_date) VALUES (%s,%s,%s,%s) "
                "ON CONFLICT DO NOTHING RETURNING 1",
                (policy_id, Jsonb(value), configuration_digest(value), policy.start),
            ).fetchone()
            row = connection.execute(
                "SELECT configuration,configuration_sha256 FROM nima.refresh_policies "
                "WHERE policy_id=%s",
                (policy_id,),
            ).fetchone()
            if row is None:
                raise WorkflowError("policy_unavailable")
            try:
                saved = refresh_intent(row[0], row[1])
            except IntentError:
                raise WorkflowError("policy_invalid") from None
            if _policy(saved) != policy:
                raise WorkflowError("policy_conflict")
            if inserted:
                connection.execute(
                    "INSERT INTO nima.refresh_events(policy_id,state) VALUES (%s,'paused')",
                    (policy_id,),
                )

    def saved(self, policy_id: UUID) -> RefreshIntent:
        with _db(self.dsn) as connection:
            row = connection.execute(
                "SELECT configuration,configuration_sha256 FROM nima.refresh_policies "
                "WHERE policy_id=%s",
                (policy_id,),
            ).fetchone()
        if row is None:
            raise WorkflowError("policy_unavailable")
        try:
            return refresh_intent(row[0], row[1])
        except IntentError:
            raise WorkflowError("policy_invalid") from None

    def options(self, policy_id: UUID) -> Policy:
        saved = self.saved(policy_id)
        return _policy(saved)

    def compatibility(self, policy_id: UUID) -> dict[str, object]:
        saved = self.saved(policy_id)
        pilot = saved.format_version == PILOT_VERSION
        failure = execution_failure(saved)
        return {
            "format_version": saved.format_version,
            "connector_version": saved.connector_version,
            "normalizer_version": saved.normalizer_version,
            "execution_compatible": failure is None,
            "compatibility_failure": failure,
            **({"schedule_hour_athens": saved.hour} if pilot else {}),
        }

    def plan(self, policy_id: UUID, day: date) -> dict[str, object]:
        policy = self.options(policy_id)
        with _db(self.dsn) as connection:
            missing = missing_dates(
                connection, policy_id, policy.start, date.fromordinal(day.toordinal() - 1)
            )
            retired = retirement(connection, policy_id) is not None
            links = policy_links(connection, policy_id)
        return {
            "policy_id": str(policy_id),
            "business_date": day.isoformat(),
            "query_dates": [
                d.isoformat()
                for d in (
                    pilot_dates(policy.start, day)
                    if policy.pilot
                    else select_dates(policy, day, missing)
                )
            ],
            "retired": retired,
            "policy_links": links,
            **self.compatibility(policy_id),
        }

    @contextmanager
    def lease(self, policy_id: UUID) -> Iterator["RefreshSession"]:
        saved = self.saved(policy_id)
        policy = _policy(saved)
        with policy_session(self.dsn, policy_id) as connection:
            yield RefreshSession(self, connection, policy_id, policy, saved)


class RefreshSession:
    def __init__(
        self,
        store: RefreshStore,
        connection: Connection,
        policy_id: UUID,
        policy: Policy,
        saved: RefreshIntent,
    ):
        self.saved = saved
        self.store, self.connection, self.policy_id, self.policy = (
            store,
            connection,
            policy_id,
            policy,
        )

    def require_execution(self) -> None:
        if retirement(self.connection, self.policy_id) is not None:
            raise WorkflowError("policy_retired")
        failure = execution_failure(self.saved)
        if failure:
            raise WorkflowError(failure)

    def state(self, state: str) -> None:
        if state not in {"paused", "pending", "enabled"}:
            raise ValueError("policy_state")
        if state == "enabled":
            self.require_execution()
        with self.connection.transaction():
            self.connection.execute(
                "UPDATE nima.refresh_policies SET state=%s WHERE policy_id=%s",
                (state, self.policy_id),
            )
            self.connection.execute(
                "INSERT INTO nima.refresh_events(policy_id,state) VALUES (%s,%s)",
                (self.policy_id, state),
            )

    def enabled(self) -> bool:
        self.require_execution()
        return self.connection.execute(
            "SELECT state FROM nima.refresh_policies WHERE policy_id=%s", (self.policy_id,)
        ).fetchone() == ("enabled",)

    def cycle(self, day: date) -> Cycle | None:
        if not self.enabled():
            raise WorkflowError("policy_paused")
        self.connection.execute(
            "UPDATE nima.refresh_policies SET last_tick_at=clock_timestamp() WHERE policy_id=%s",
            (self.policy_id,),
        )
        row = self.connection.execute(
            "SELECT cycle_id,business_date,query_dates FROM nima.refresh_cycles "
            "WHERE policy_id=%s AND (business_date=%s OR completed_at IS NULL) "
            "ORDER BY business_date LIMIT 1",
            (self.policy_id, day),
        ).fetchone()
        if row:
            if row[1] != day:
                raise WorkflowError("cycle_unresolved")
            return Cycle(cast(UUID, row[0]), day, tuple(cast(list[date], row[2])))
        dates = (
            pilot_dates(self.policy.start, day)
            if self.policy.pilot
            else select_dates(
                self.policy,
                day,
                missing_dates(
                    self.connection,
                    self.policy_id,
                    self.policy.start,
                    date.fromordinal(day.toordinal() - 1),
                ),
            )
        )
        if not dates:
            return None
        cycle = Cycle(uuid4(), day, dates)
        self.connection.execute(
            "INSERT INTO nima.refresh_cycles(cycle_id,policy_id,business_date,query_dates) "
            "VALUES (%s,%s,%s,%s)",
            (cycle.cycle_id, self.policy_id, day, list(dates)),
        )
        return cycle

    def open_cycle(self) -> Cycle | None:
        row = self.connection.execute(
            "SELECT cycle_id,business_date,query_dates FROM nima.refresh_cycles "
            "WHERE policy_id=%s AND completed_at IS NULL",
            (self.policy_id,),
        ).fetchone()
        if row is None:
            return None
        return Cycle(cast(UUID, row[0]), cast(date, row[1]), tuple(cast(list[date], row[2])))

    def blocked(self) -> bool:
        return self.connection.execute(
            "SELECT EXISTS(SELECT 1 FROM nima.refresh_windows w "
            "JOIN nima.workflow_requests r USING(request_id) WHERE w.policy_id=%s "
            "AND w.completed_at IS NULL AND (w.dispatch_state='sending' "
            "OR r.status IN ('partial','failed','deferred')))",
            (self.policy_id,),
        ).fetchone() == (True,)

    def children(self, cycle: Cycle) -> tuple[Child, ...]:
        self.require_execution()
        for day in cycle.dates:
            request = uuid5(cycle.cycle_id, day.isoformat())
            RequestStore(self.store.dsn).submit(
                request,
                Query(day, day, self.policy.buyers),
                self.policy.root,
                limits=PILOT_LIMITS if self.policy.pilot else None,
            )
            self.connection.execute(
                "INSERT INTO nima.refresh_windows(cycle_id,policy_id,query_date,request_id) "
                "VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                (cycle.cycle_id, self.policy_id, day, request),
            )
        rows = self.connection.execute(
            "SELECT query_date,request_id,dispatch_state,completed_at IS NOT NULL "
            "FROM nima.refresh_windows WHERE cycle_id=%s ORDER BY query_date",
            (cycle.cycle_id,),
        ).fetchall()
        return tuple(Child(*cast(tuple[date, UUID, str, bool], row)) for row in rows)

    def dispatch_state(self, request: UUID, state: str) -> None:
        if state not in {"sending", "accepted"}:
            raise ValueError("dispatch_state")
        if state == "sending":
            self.require_execution()
        self.connection.execute(
            "UPDATE nima.refresh_windows SET dispatch_state=%s "
            "WHERE policy_id=%s AND request_id=%s",
            (state, self.policy_id, request),
        )
