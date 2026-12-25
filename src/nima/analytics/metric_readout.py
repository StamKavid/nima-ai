"""Steps metric readouts share: parity, hashes, labels, the report envelope and closed errors."""

import hashlib
import json
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import asdict
from typing import Protocol

from psycopg.types.json import Jsonb

from nima.analytics.reconcile import ReconciliationError, VerifiedPage
from nima.analytics.request import RequestError
from nima.analytics.result import MAX_RESULT_BYTES, ReadoutError
from nima.analytics.snapshot import SnapshotError, connected
from nima.graph.pilot_archive import PilotArchiveError
from nima.identity import AssessmentError
from nima.identity.artifacts import encode
from nima.semantics.participation import SemanticError
from nima.storage.connection import Connection


class Request(Protocol):
    @property
    def request_sha256(self) -> str: ...
    def semantic_payload(self) -> dict[str, object]: ...


class Result(Protocol):
    def payload(self) -> object: ...


@contextmanager
def verifying(refused_input: type[ValueError] = SemanticError) -> Iterator[None]:
    """Close every failure between reading a cohort and holding its verified report.

    ``refused_input`` is the metric's own input error; CPV defines a separate one.

    The supplier/buyer readout does not use this: it lets an unexpected value error propagate.
    """
    try:
        yield
    except ReadoutError:
        raise
    except (SnapshotError, ReconciliationError, RequestError) as error:
        raise ReadoutError(error.reason) from None
    except PilotArchiveError:
        raise ReadoutError("analytics_archive") from None
    except refused_input:
        raise ReadoutError("analytics_input") from None
    except (KeyError, TypeError, ValueError, IndexError):
        raise ReadoutError("analytics_evidence") from None
    except OSError:
        raise ReadoutError("analytics_output") from None


@contextmanager
def exporting(vocabulary: str = "analytics") -> Iterator[None]:
    """Close request-file and publication failures around one export."""
    try:
        yield
    except RequestError as error:
        raise ReadoutError(error.reason) from None
    except AssessmentError as error:
        reason = "limit" if error.reason == "assessment_limit" else "output"
        raise ReadoutError(f"{vocabulary}_{reason}") from None
    except OSError:
        raise ReadoutError(f"{vocabulary}_output") from None


def require_parity(dsn: str, sql: str, parameters: tuple[object, ...], payload: object) -> None:
    """The reference SQL, run on the given inputs, must return exactly the provider's document."""

    def calculated(connection: Connection) -> object:
        row = connection.execute(sql, parameters).fetchone()
        return None if row is None else row[0]

    if connected(dsn, calculated) != payload:
        raise ReadoutError("analytics_metric")


def require_sql_parity(
    dsn: str,
    sql: str,
    rows: list[dict[str, object]],
    parameters: tuple[object, ...],
    payload: object,
) -> None:
    """Parity for a metric whose first input is one JSON list of observation rows."""
    require_parity(dsn, sql, (Jsonb(rows), *parameters), payload)


def definition_hash(policy: dict[str, object]) -> str:
    return hashlib.sha256(
        json.dumps(policy, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def cohort_hash(document: dict[str, object]) -> str:
    body = json.dumps(
        document, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":")
    )
    return hashlib.sha256(body.encode()).hexdigest()


def selection_label(observation_id: int, decision: tuple[tuple[int, ...], bool] | None) -> str:
    """How a stored observation relates to the metric's record selection."""
    if decision is None:
        return "after_cutoff"
    observation_ids, ambiguous = decision
    if observation_id not in observation_ids:
        return "earlier_observation"
    return "ambiguous_revision" if ambiguous else "selected"


def encode_artifact(body: Mapping[str, object]) -> bytes:
    try:
        encoded = encode(body)
    except AssessmentError:
        raise ReadoutError("analytics_limit") from None
    if len(encoded) > MAX_RESULT_BYTES:
        raise ReadoutError("analytics_limit")
    return encoded


def report(
    version: str,
    policy: dict[str, object],
    result: Result,
    request: Request,
    document: dict[str, object] | None,
    pages: tuple[VerifiedPage, ...],
    *,
    quality: dict[str, object],
    interpretation_limits: list[str],
    evidence: list[dict[str, object]],
    **extra: object,
) -> bytes:
    """The one report shape for cohort metrics; ``document`` is None only when nothing was read."""
    return encode_artifact(
        {
            **extra,
            "version": version,
            "source": "kimdis.contract",
            "metric": {
                "definition": policy,
                "definition_sha256": definition_hash(policy),
                "result": result.payload(),
            },
            "request": request.semantic_payload(),
            "request_sha256": request.request_sha256,
            "cohort_sha256": None if document is None else cohort_hash(document),
            "quality": quality,
            "interpretation_limits": interpretation_limits,
            "verified_pages": [{**asdict(page), "run_id": str(page.run_id)} for page in pages],
            "evidence": evidence,
        }
    )
