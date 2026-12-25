"""U4 fitness over one fresh two-capture preparation; no source requests or journal writes."""

from dataclasses import asdict
from pathlib import Path
from typing import cast

from nima.analytics.change_readout import PreparedChangeReadout, prepare_change_result
from nima.analytics.change_request import ChangeRequest, decode_change_request, read_change_request
from nima.analytics.metric_readout import cohort_hash
from nima.analytics.result import MAX_RESULT_BYTES
from nima.analytics.run_facts import query_sha256
from nima.contracts import acceptance as policy
from nima.dataops.acceptance_files import AcceptanceError
from nima.dataops.captured_report import (
    capture_counts,
    check_ids,
    check_pages,
    check_request,
    quarantined,
    read_cohort,
    read_report,
    run_bindings,
)
from nima.dataops.data_fitness import (
    CHECKS,
    AcceptanceExport,
    PreparedAcceptance,
    Statement,
    check_command,
    identity,
    number,
    pinned_policy,
    published,
    raising,
    read_request_file,
    reconstruct,
    refuse,
    rows,
    seal,
    text,
)
from nima.dataops.data_fitness import (
    MAX_ACCEPTANCE_BYTES as MAX_ACCEPTANCE_BYTES,
)
from nima.identity.artifacts import encode, publish
from nima.semantics.observed_change import CapturedVersion, MetricResult, sql_rows
from nima.semantics.selection import Selected, select_latest

FORMAT = "nima-change-acceptance-v1"
_VERSION = "nima-observed-change-v1"
_STATUSES = frozenset({"incomparable", "observed_changes", "no_observed_change"})


class ChangeAcceptanceError(AcceptanceError):
    """Closed reasons without source values, selections or paths."""


class PreparedChangeAcceptance(PreparedAcceptance):
    """Keeps this use's result distinct from every other use's."""


class ChangeAcceptanceExport(AcceptanceExport):
    """Terminal summary of one published sidecar."""


def _facts(
    request: ChangeRequest, prepared: PreparedChangeReadout
) -> tuple[policy.DatasetFacts, dict[str, object]]:
    result = prepared.metric
    if not isinstance(result, MetricResult) or not isinstance(prepared.pages, tuple):
        raise refuse()
    # Public validation of the typed capture vocabulary; no metric recomputation.
    sql_rows(prepared.earlier, prepared.later)
    report = read_report(
        prepared.body,
        request,
        result,
        version=_VERSION,
        root="version source metric request request_sha256 cohort_sha256 run_facts quality "
        "interpretation_limits verified_pages evidence",
        metric="observed_change_between_captures.v1",
        definition="metric status source abstains reasons categories changed missing revision "
        "sql_sha256",
        statuses=_STATUSES,
    )
    body, definition = report.body, report.definition
    for name in ("abstains", "changed", "missing", "revision"):
        text(definition[name])
    allowed = {"no_runs", "not_later", "quarantined_records", "query_mismatch", "run_incomplete"}
    if (
        definition["reasons"] != sorted(allowed)
        or definition["categories"]
        != ["added", "changed", "missing_from_later_capture", "unchanged"]
        or result.reasons != tuple(sorted(set(result.reasons)))
        or set(result.reasons) - allowed
    ):
        raise refuse()
    captures = (prepared.earlier, prepared.later)
    expected_facts = {}
    for label, capture, ids in zip(
        ("earlier", "later"),
        captures,
        (request.earlier_run_ids, request.later_run_ids),
        strict=True,
    ):
        if tuple(r.run_id for r in capture.runs) != tuple(str(r) for r in ids):
            raise refuse()
        expected_facts[label] = [
            {
                **asdict(r),
                "observed_from": r.observed_from.isoformat(),
                "observed_to": r.observed_to.isoformat(),
            }
            for r in capture.runs
        ]
    if encode(body["run_facts"]) != encode(expected_facts):
        raise refuse()
    runs = (*prepared.earlier.runs, *prepared.later.runs)
    quarantine = sum(r.quarantined for r in runs)
    incomparable = prepared.cohort_json is None
    quality = {
        "completeness": "decided_from_stored_counters",
        "raw_bytes": "not_performed_incomparable"
        if incomparable
        else "verified_against_archived_bytes",
        "source_current": "not_established",
        "lineage": "record_to_original_not_field_level",
    }
    if (
        body["quality"] != quality
        or incomparable != bool(result.reasons)
        or incomparable != (result.status == "incomparable")
    ):
        raise refuse()
    if incomparable:
        if (
            body["cohort_sha256"] is not None
            or prepared.pages
            or body["verified_pages"] != []
            or body["evidence"] != []
            or any(c.versions for c in captures)
            or any(asdict(result.counts).values())
            or result.added
            or result.changed
            or result.missing_from_later_capture
            or result.unchanged
            or result.earlier.records != 0
            or result.later.records != 0
            or result.earlier.ambiguous_source_ids
            or result.later.ambiguous_source_ids
        ):
            raise refuse()
        bindings: tuple[policy.RunBinding, ...] = ()
        counts: tuple[policy.Count, ...] = (
            policy.Count("quarantined", "quarantined_record", quarantine),
        )
        complete = policy.CheckResult("capture_completeness", "passed", "ok")
        if quarantine:
            complete = policy.CheckResult("capture_completeness", "failed", "quarantined_records")
        elif "run_incomplete" in result.reasons or "no_runs" in result.reasons:
            complete = policy.CheckResult("capture_completeness", "failed", "incomplete_capture")
        checks = tuple(
            complete
            if c == "capture_completeness"
            else policy.CheckResult(c, "failed", result.reasons[0])
            if c == "comparability"
            else policy.CheckResult(c, "not_assessed", "proof_unavailable")
            for c in CHECKS
        )
    else:
        bindings, counts = _coverage(request, prepared, body, quarantine)
        checks = tuple(policy.CheckResult(c, "passed", "ok") for c in CHECKS)
    return policy.DatasetFacts(
        policy.DatasetBinding(
            "U4",
            request.request_sha256,
            cast(str | None, body["cohort_sha256"]),
            max(r.observed_to for r in runs),
            bindings,
            report.definition_sha256,
            cast(str, definition["sql_sha256"]),
        ),
        result.status,
        checks,
        counts,
    ), definition


def _coverage(
    request: ChangeRequest,
    prepared: PreparedChangeReadout,
    body: dict[str, object],
    quarantine: int,
) -> tuple[tuple[policy.RunBinding, ...], tuple[policy.Count, ...]]:
    cohort = read_cohort(prepared.cohort_json)
    if body["cohort_sha256"] != cohort_hash(cohort.document) or quarantined(cohort) != quarantine:
        raise refuse()
    check_pages(body["verified_pages"], cohort, prepared.pages)
    bindings = run_bindings(cohort, request.run_ids)
    facts = {r.run_id: r for c in (prepared.earlier, prepared.later) for r in c.runs}
    for run in cohort.runs:
        query = cast(dict[str, object], run["query"])
        if query_sha256(query) != facts[text(run["run_id"])].query_sha256:
            raise refuse()
    evidence = rows(body["evidence"])
    versions = {
        v.observation_id: (v, label)
        for label, c in (("earlier", prepared.earlier), ("later", prepared.later))
        for v in c.versions
    }
    check_ids(sorted(versions), cohort.records, evidence)
    page_map = {(p["run_id"], p["page_number"]): p for p in cohort.pages}
    for record, cited in zip(cohort.records, evidence, strict=True):
        version, label = versions[cast(int, record["observation_id"])]
        page = page_map[record["run_id"], record["page_number"]]
        if (
            cited
            != {
                "observation_id": version.observation_id,
                "capture": label,
                "source_id": version.source_id,
                "content_sha256": version.content_sha256,
                "run_id": record["run_id"],
                "page_number": record["page_number"],
                "json_pointer": f"/content/{number(record['record_index'])}",
                "observed_at": page["observed_at"],
            }
            or record["run_id"]
            not in {
                r.run_id for r in (prepared.earlier if label == "earlier" else prepared.later).runs
            }
            or record["source_id"] != version.source_id
            or record["content_sha256"] != version.content_sha256
            or page["observed_at"] != version.observed_at.isoformat()
        ):
            raise refuse()
    selected, ambiguous = _categories(prepared)
    counts = (
        *capture_counts(cohort),
        policy.Count("selected_records", "source_record", len(selected)),
        policy.Count("ambiguous_records", "source_record", len(ambiguous)),
    )
    return bindings, counts


def _categories(prepared: PreparedChangeReadout) -> tuple[set[str], set[str]]:
    """Check typed witnesses with the public selector, not a second U4 calculation."""
    result = prepared.metric
    maps = []
    for capture, summary in zip(
        (prepared.earlier, prepared.later), (result.earlier, result.later), strict=True
    ):
        selections = (
            select_latest(capture.versions, max(v.observed_at for v in capture.versions))
            if capture.versions
            else ()
        )
        current = {s.source_id: s for s in selections if not s.ambiguous}
        if (
            summary.run_ids != tuple(sorted(r.run_id for r in capture.runs))
            or summary.query_hashes != tuple(sorted({r.query_sha256 for r in capture.runs}))
            or number(summary.records) != len(current)
            or summary.ambiguous_source_ids != tuple(s.source_id for s in selections if s.ambiguous)
        ):
            raise refuse()
        maps.append(current)
    before, after = maps

    def witness(
        side: dict[str, Selected[CapturedVersion]], sid: str, digest: str, ids: tuple[int, ...]
    ) -> None:
        item = side[sid]
        if set(item.versions) != {digest} or ids != tuple(
            sorted(v.observation_id for v in item.current)
        ):
            raise refuse()

    for added in result.added:
        if added.source_id in before:
            raise refuse()
        witness(after, added.source_id, added.later_version, added.later_observation_ids)
    for missing in result.missing_from_later_capture:
        if missing.source_id in after:
            raise refuse()
        witness(before, missing.source_id, missing.earlier_version, missing.earlier_observation_ids)
    for changed in result.changed:
        if changed.earlier_version == changed.later_version:
            raise refuse()
        witness(before, changed.source_id, changed.earlier_version, changed.earlier_observation_ids)
        witness(after, changed.source_id, changed.later_version, changed.later_observation_ids)
    for sid in result.unchanged:
        if set(before[sid].versions) != set(after[sid].versions):
            raise refuse()
    groups = (
        {r.source_id for r in result.added},
        {r.source_id for r in result.changed},
        {r.source_id for r in result.missing_from_later_capture},
        set(result.unchanged),
    )
    selected = set().union(*groups)
    ambiguous = set(result.earlier.ambiguous_source_ids) | set(result.later.ambiguous_source_ids)
    if (
        sum(map(len, groups)) != len(selected)
        or selected & ambiguous
        or tuple(number(n) for n in asdict(result.counts).values()) != tuple(map(len, groups))
        or tuple(
            len(x)
            for x in (
                result.added,
                result.changed,
                result.missing_from_later_capture,
                result.unchanged,
            )
        )
        != tuple(map(len, groups))
        or selected != (set(before) | set(after)) - ambiguous
    ):
        raise refuse()
    return selected, ambiguous


def _state(request: ChangeRequest, prepared: PreparedChangeReadout, subject: str) -> Statement:
    rules = pinned_policy()
    facts, definition = _facts(request, prepared)
    return Statement(
        FORMAT,
        rules,
        facts,
        {
            "version": _VERSION,
            "artifact_sha256": subject,
            "request_sha256": request.request_sha256,
            "cohort_sha256": facts.binding.cohort_sha256,
            "capture_end": facts.binding.cutoff.isoformat(),
            "time_basis": "stored_capture_end",
            "captures": request.semantic_payload(),
            "verification_scope": "sql_comparability_only"
            if prepared.cohort_json is None
            else "verified_two_capture_cohort",
            "raw_bytes": "not_performed_incomparable"
            if prepared.cohort_json is None
            else "verified_against_archived_bytes",
            "reasons": list(prepared.metric.reasons),
            "run_profiles": [asdict(r) for r in facts.binding.runs],
            "evidence_scope": "not_performed_incomparable"
            if prepared.cohort_json is None
            else "all_admitted_pages",
            "diagnostic_scope": {
                "selected_records": "distinct_category_union",
                "ambiguous_records": "distinct_ambiguity_union",
            },
            "metric": identity("metric", definition, facts),
        },
        [
            "Data fitness for two captured publication sets; no metric certification.",
            "Missing from the later capture is not deletion or a legal event.",
            "SQL-only abstention does not establish original-byte integrity or archive health.",
            "Unavailable measurements are not zero; no source-current or national coverage claim.",
        ],
    )


def prepare_change_acceptance(
    dsn: str, request: ChangeRequest, report: Path
) -> PreparedChangeAcceptance:
    with raising(ChangeAcceptanceError):
        check_command(dsn, report)
        check_request(request, ChangeRequest, decode_change_request)
        fresh = reconstruct(
            report,
            MAX_RESULT_BYTES,
            lambda _: prepare_change_result(dsn, request),
            PreparedChangeReadout,
        )
        body, assessment = seal(
            lambda: _state(request, fresh, report.stem), limit=MAX_ACCEPTANCE_BYTES
        )
    return PreparedChangeAcceptance(body, assessment, report.stem)


def export_change_acceptance(
    dsn: str, request_file: Path, report: Path, output_directory: Path
) -> ChangeAcceptanceExport:
    with raising(ChangeAcceptanceError):
        request = read_request_file(request_file, output_directory, read_change_request)
        prepared = prepare_change_acceptance(dsn, request, report)
        digest = published(lambda: publish(output_directory, prepared.body))
    return ChangeAcceptanceExport.of(digest, prepared)
