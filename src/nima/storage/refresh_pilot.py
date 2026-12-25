"""Source admission for a persisted KIMDIS pilot child."""

from uuid import UUID

from nima.ingestion.config import PILOT_ATTEMPTS, PILOT_VERSION
from nima.refresh import PILOT_DAYS
from nima.storage.connection import Connection


def pilot_policy(connection: Connection, request: UUID) -> UUID | None:
    row = connection.execute(
        """SELECT w.policy_id FROM nima.refresh_windows w
        JOIN nima.refresh_policies p USING(policy_id)
        WHERE w.request_id=%s AND p.configuration->>'version'=%s""",
        (request, PILOT_VERSION),
    ).fetchone()
    return row[0] if row and isinstance(row[0], UUID) else None


def admission_failure(connection: Connection, policy: UUID, request: UUID) -> str | None:
    """The caller holds the source lease while checking and reserving an attempt."""
    allowed = connection.execute(
        """SELECT 1 FROM nima.refresh_windows w JOIN nima.refresh_cycles c USING(cycle_id,policy_id)
        JOIN nima.refresh_policies p USING(policy_id)
        WHERE w.policy_id=%s AND w.request_id=%s AND p.state='enabled'
        AND w.dispatch_state='accepted' AND c.completed_at IS NULL
        AND c.business_date=(clock_timestamp() AT TIME ZONE 'Europe/Athens')::date
        AND c.business_date-p.start_date BETWEEN 1 AND %s
        AND w.query_date>=p.start_date AND w.query_date<c.business_date
        AND NOT EXISTS (SELECT 1 FROM nima.refresh_retirements WHERE policy_id=p.policy_id)""",
        (policy, request, PILOT_DAYS),
    ).fetchone()
    if allowed is None:
        return "pilot_window"
    used = connection.execute(
        """SELECT coalesce(sum(r.attempts),0),
            bool_or(r.request_id<>%s AND r.executions>0 AND r.status<>'complete')
        FROM nima.refresh_windows w JOIN nima.workflow_requests r USING(request_id)
        WHERE w.policy_id=%s""",
        (request, policy),
    ).fetchone()
    if used is None or not isinstance(used[0], int) or used[0] >= PILOT_ATTEMPTS:
        return "pilot_budget"
    return "pilot_incomplete" if used[1] else None
