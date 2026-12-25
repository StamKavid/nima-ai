"""Checks shared by the KIMDIS contract metrics (U1-U4) before each use's own rules.

Every function compares a report with the evidence rebuilt beside it; none recomputes a metric.
"""

from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol, cast
from uuid import UUID

from nima.analytics.metric_readout import definition_hash
from nima.analytics.reconcile import VerifiedPage
from nima.analytics.snapshot import MAX_INPUT_BYTES
from nima.contracts import acceptance as policy
from nima.contracts.history import valid_digest
from nima.dataops.acceptance_files import AcceptanceError
from nima.dataops.data_fitness import (
    CHECKS,
    fields,
    load,
    number,
    refuse,
    requested,
    rows,
    text,
    texts,
)
from nima.identity.artifacts import encode

_PAGE = ("run_id", "page_number", "raw_sha256", "byte_length", "observed_at", "record_count")
_RUN = (
    "run_id query connector_version normalizer_version status managed next_page "
    "total_records total_pages page_size quarantine_count"
)
_RUN_COUNTERS = ("next_page", "total_records", "total_pages", "page_size", "quarantine_count")


class _Binding(Protocol):
    @property
    def run_id(self) -> UUID: ...
    @property
    def root(self) -> Path: ...


class Request(Protocol):
    @property
    def archive_bindings(self) -> Sequence[_Binding]: ...
    @property
    def request_sha256(self) -> str: ...
    def semantic_payload(self) -> dict[str, object]: ...


class Result(Protocol):
    @property
    def status(self) -> str: ...
    def payload(self) -> object: ...


@dataclass(frozen=True)
class Report:
    body: dict[str, object]
    definition: dict[str, object]
    definition_sha256: str


@dataclass(frozen=True)
class Cohort:
    document: dict[str, object]
    runs: list[dict[str, object]]
    pages: list[dict[str, object]]
    records: list[dict[str, object]]


def check_request[T: Request](request: T, expected: type[T], decode: Callable[[bytes], T]) -> None:
    """A programmatic request must survive the same strict decoder as a request file."""
    try:
        if not isinstance(request, expected):
            raise AcceptanceError("acceptance_input")
        value = {
            **request.semantic_payload(),
            "archive_bindings": [
                {"run_id": str(b.run_id), "root": str(b.root)} for b in request.archive_bindings
            ],
        }
        if requested(lambda: decode(encode(value))) != request:
            raise AcceptanceError("acceptance_input")
    except AcceptanceError:
        raise
    except (ValueError, TypeError, AttributeError):
        raise AcceptanceError("acceptance_input") from None


def read_report(
    raw: bytes,
    request: Request,
    result: Result,
    *,
    version: str,
    root: str,
    metric: str,
    definition: str,
    statuses: frozenset[str],
) -> Report:
    """The report must name this request, this metric and exactly the rebuilt result."""
    body = fields(load(raw), root)
    reported = fields(body["metric"], "definition definition_sha256 result")
    rules = fields(reported["definition"], definition)
    if (
        body["version"] != version
        or body["source"] != "kimdis.contract"
        or body["request"] != request.semantic_payload()
        or body["request_sha256"] != request.request_sha256
        or rules["metric"] != metric
        or rules["source"] != "kimdis.contract"
        or rules["status"] not in {"draft", "reviewed", "certified"}
        or not valid_digest(rules["sql_sha256"])
        or definition_hash(rules) != reported["definition_sha256"]
        or encode(reported["result"]) != encode(result.payload())
        or result.status not in statuses
    ):
        raise refuse()
    texts(body["interpretation_limits"])
    return Report(body, rules, reported["definition_sha256"])


def read_cohort(document: object) -> Cohort:
    if not isinstance(document, str):
        raise refuse()
    if len(document.encode()) > MAX_INPUT_BYTES:
        raise AcceptanceError("acceptance_limit")
    value = fields(load(document), "runs pages records")
    return Cohort(value, rows(value["runs"]), rows(value["pages"]), rows(value["records"]))


def check_pages(
    reported: object, cohort: Cohort, verified: tuple[VerifiedPage, ...] | None = None
) -> None:
    view = encode([{name: row[name] for name in _PAGE} for row in cohort.pages])
    if encode(rows(reported)) != view:
        raise refuse()
    if verified is not None and view != encode(
        [{**asdict(page), "run_id": str(page.run_id)} for page in verified]
    ):
        raise refuse()


def check_ids(ids: Sequence[object], *tables: list[dict[str, object]]) -> None:
    """Positive unique observation IDs, in the same order in every table."""
    expected = tuple(number(value) for value in ids)
    if (
        not all(expected)
        or len(expected) != len(set(expected))
        or any(tuple(number(r["observation_id"]) for r in table) != expected for table in tables)
    ):
        raise refuse()


def check_citation(
    record: dict[str, object], cited: dict[str, object], cohort_pages: set[tuple[object, object]]
) -> None:
    same = ("source_id", "normalizer_version", "content_sha256", "run_id", "page_number")
    if (
        any(record[k] != cited[k] for k in same)
        or (record["run_id"], record["page_number"]) not in cohort_pages
        or cited["json_pointer"] != f"/content/{number(record['record_index'])}"
    ):
        raise refuse()


def page_keys(cohort: Cohort) -> set[tuple[object, object]]:
    return {(p["run_id"], p["page_number"]) for p in cohort.pages}


def run_bindings(cohort: Cohort, run_ids: Sequence[UUID]) -> tuple[policy.RunBinding, ...]:
    """Only complete managed runs, exactly those requested and in the requested order."""
    bindings = []
    for row in cohort.runs:
        run = fields(row, _RUN)
        if (
            run["managed"] is not True
            or run["status"] != "complete"
            or not isinstance(run["query"], dict)
        ):
            raise refuse()
        for name in _RUN_COUNTERS:
            number(run[name])
        bindings.append(
            policy.RunBinding(
                "kimdis",
                text(run["run_id"]),
                text(run["connector_version"]),
                text(run["normalizer_version"]),
            )
        )
    if [b.run_id for b in bindings] != [str(run_id) for run_id in run_ids]:
        raise refuse()
    return tuple(bindings)


def quarantined(cohort: Cohort) -> int:
    return sum(number(run["quarantine_count"]) for run in cohort.runs)


def capture_counts(cohort: Cohort) -> tuple[policy.Count, ...]:
    return (
        policy.Count("observations", "observation", len(cohort.records)),
        policy.Count("pages", "page", len(cohort.pages)),
        policy.Count(
            "page_records", "reported_record", sum(number(p["record_count"]) for p in cohort.pages)
        ),
        policy.Count("quarantined", "quarantined_record", quarantined(cohort)),
    )


def single_capture_facts(
    use: str,
    report: Report,
    cohort_sha256: object,
    cutoff: datetime,
    runs: tuple[policy.RunBinding, ...],
    status: str,
    counts: tuple[policy.Count, ...],
) -> policy.DatasetFacts:
    """Facts for a use whose reconcilers all passed; only a two-capture use compares."""
    return policy.DatasetFacts(
        policy.DatasetBinding(
            use,
            cast(str, report.body["request_sha256"]),
            cast(str, cohort_sha256),
            cutoff,
            runs,
            report.definition_sha256,
            cast(str, report.definition["sql_sha256"]),
        ),
        status,
        tuple(
            policy.CheckResult(c, "not_applicable", "not_required_for_use")
            if c == "comparability"
            else policy.CheckResult(c, "passed", "ok")
            for c in CHECKS
        ),
        counts,
    )
