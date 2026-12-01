"""Run pilot children in sequence so a failed window stops the observation."""

from datetime import date

from nima.ingestion.config import PILOT_DAYS
from nima.orchestration.pipeline import (
    collect_request,
    prepare_request,
    project_request,
)
from nima.orchestration.refresh import pilot_dates
from nima.storage.refresh import RefreshSession
from nima.storage.refresh_progress import reconcile
from nima.storage.workflows import WorkflowError


def run_day(session: RefreshSession, day: date) -> None:
    """Reuse normal ingestion and projection without queueing later source requests."""
    dates = pilot_dates(session.policy.start, day)
    success = False
    try:
        current = session.connection.execute(
            "SELECT (clock_timestamp() AT TIME ZONE 'Europe/Athens')::date"
        ).fetchone()
        if not dates or current != (day,):
            raise WorkflowError("pilot_window")
        prior = session.connection.execute(
            "SELECT count(*) FROM nima.refresh_cycles WHERE policy_id=%s "
            "AND business_date<%s AND completed_at IS NOT NULL",
            (session.policy_id, day),
        ).fetchone()
        if prior != (len(dates) - 1,):
            raise WorkflowError("pilot_gap")
        cycle = session.cycle(day)
        if cycle is None or cycle.dates != dates:
            raise WorkflowError("pilot_window")
        # On replay, credit already finalized children before reading the work list.
        reconcile(session)
        dsn = session.store.dsn
        for child in session.children(cycle):
            if child.complete:
                continue
            session.dispatch_state(child.request, "accepted")
            prepare_request(dsn, child.request)
            collect_request(dsn, child.request)
            for _ in range(100):
                if project_request(dsn, child.request)["remaining_events"] == 0:
                    break
            else:
                raise WorkflowError("projection_budget")
            reconcile(session)
        success = reconcile(session)
        if not success:
            raise WorkflowError("pilot_incomplete")
    finally:
        if not success or len(dates) == PILOT_DAYS:
            session.state("paused")
