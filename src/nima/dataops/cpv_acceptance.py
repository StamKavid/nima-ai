"""U2 fitness over one fresh CPV preparation; no source requests or journal writes."""

from dataclasses import asdict
from pathlib import Path

from nima.analytics.cpv_readout import PreparedCpvReadout, prepare_cpv_result
from nima.analytics.cpv_request import CpvRequest, decode_cpv_request, read_cpv_request
from nima.analytics.metric_readout import cohort_hash
from nima.analytics.result import MAX_RESULT_BYTES
from nima.contracts import acceptance as policy
from nima.dataops.acceptance_files import AcceptanceError
from nima.dataops.captured_report import (
    capture_counts,
    check_citation,
    check_ids,
    check_pages,
    check_request,
    page_keys,
    read_cohort,
    read_report,
    run_bindings,
    single_capture_facts,
)
from nima.dataops.data_fitness import (
    MAX_ACCEPTANCE_BYTES as MAX_ACCEPTANCE_BYTES,
)
from nima.dataops.data_fitness import (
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
from nima.identity.artifacts import publish
from nima.semantics.cpv_period import MetricResult

FORMAT = "nima-cpv-acceptance-v1"
_VERSION = "nima-cpv-period-v1"
_STATUSES = frozenset(
    {
        "empty_capture",
        "no_observations_before_cutoff",
        "observed_activity",
        "selection_unresolved",
        "no_observed_activity",
    }
)


class CpvAcceptanceError(AcceptanceError):
    """Closed reasons without source values, selections or paths."""


class PreparedCpvAcceptance(PreparedAcceptance):
    """Keeps this use's result distinct from every other use's."""


class CpvAcceptanceExport(AcceptanceExport):
    """Terminal summary of one published sidecar."""


def _facts(
    request: CpvRequest, prepared: PreparedCpvReadout
) -> tuple[policy.DatasetFacts, dict[str, object]]:
    result = prepared.metric
    if (
        not isinstance(result, MetricResult)
        or not isinstance(prepared.observations, tuple)
        or not isinstance(prepared.pages, tuple)
    ):
        raise refuse()
    cohort = read_cohort(prepared.cohort_json)
    report = read_report(
        prepared.body,
        request,
        result,
        version=_VERSION,
        root="version source metric request request_sha256 cohort_sha256 quality "
        "interpretation_limits verified_pages evidence",
        metric="captured_record_count_by_cpv_period.v1",
        definition="metric status source normalizer time_model period cpv taxonomy_validation "
        "unclassified unknown_period revision grain cancellation overlap sql_sha256",
        statuses=_STATUSES,
    )
    body = report.body
    for value in report.definition.values():
        text(value)
    expected_quality = {
        "raw_bytes": "verified_against_archived_bytes",
        "cpv": "re_extracted_from_archived_bytes_not_checked_against_taxonomy",
        "coverage": "selected_complete_runs_only",
        "source_current": "not_established",
        "lineage": "record_to_original_not_field_level",
    }
    if body["cohort_sha256"] != cohort_hash(cohort.document) or body["quality"] != expected_quality:
        raise refuse()
    check_pages(body["verified_pages"], cohort, prepared.pages)
    evidence = rows(body["evidence"])
    check_ids([o.observation_id for o in prepared.observations], cohort.records, evidence)
    pages = page_keys(cohort)
    for observation, record, cited in zip(
        prepared.observations, cohort.records, evidence, strict=True
    ):
        check_citation(record, cited, pages)
        if (
            record["source_id"] != observation.source_id
            or record["normalizer_version"] != observation.normalizer_version
            or record["content_sha256"] != observation.content_sha256
            or cited["observed_at"] != observation.observed_at.isoformat()
            or cited["reported_submission_text"] != observation.submitted_text
            or cited["cancelled"] is not observation.cancelled
        ):
            raise refuse()
    runs = run_bindings(cohort, request.run_ids)
    record_ids = [text(r.source_id) for r in result.records]
    if (
        len(record_ids) != len(set(record_ids))
        or result.ambiguous_source_ids != tuple(r.source_id for r in result.records if r.ambiguous)
        or any(type(r.ambiguous) is not bool for r in result.records)
    ):
        raise refuse()
    selected = tuple(r for r in result.records if not r.ambiguous)
    coverage = result.coverage
    for value in asdict(coverage).values():
        number(value)
    classes = ("classified", "unclassified_no_reported_code", "unclassified_metadata_unavailable")
    dates = ("parsed", "absent", "unparseable")
    if (
        coverage.selected_records != len(selected)
        or tuple(sum(r.classification == c for r in selected) for c in classes)
        != (
            coverage.classified,
            coverage.unclassified_no_reported_code,
            coverage.unclassified_metadata_unavailable,
        )
        or tuple(sum(r.date_outcome == d for r in selected) for d in dates)
        != (coverage.period_parsed, coverage.period_absent, coverage.period_unparseable)
        or sum(getattr(coverage, c) for c in classes) != len(selected)
        or coverage.period_parsed + coverage.period_absent + coverage.period_unparseable
        != len(selected)
        or any(r.cancelled is not None and type(r.cancelled) is not bool for r in selected)
    ):
        raise refuse()
    counts = (
        *capture_counts(cohort),
        policy.Count("selected_records", "source_record", len(selected)),
        policy.Count("ambiguous_records", "source_record", len(result.ambiguous_source_ids)),
        policy.Count(
            "unknown_dates", "source_record", coverage.period_absent + coverage.period_unparseable
        ),
        policy.Count(
            "unclassified_cpv",
            "source_record",
            coverage.unclassified_no_reported_code + coverage.unclassified_metadata_unavailable,
        ),
        policy.Count(
            "unknown_cancellations", "source_record", sum(r.cancelled is None for r in selected)
        ),
        policy.Count(
            "cancelled_records", "source_record", sum(r.cancelled is True for r in selected)
        ),
    )
    facts = single_capture_facts(
        "U2",
        report,
        body["cohort_sha256"],
        request.observation_cutoff,
        runs,
        result.status,
        counts,
    )
    return facts, report.definition


def _state(request: CpvRequest, prepared: PreparedCpvReadout, subject: str) -> Statement:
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
            "observation_cutoff": request.observation_cutoff.isoformat(),
            "run_profiles": [asdict(r) for r in facts.binding.runs],
            "evidence_scope": "all_admitted_pages",
            "diagnostic_scope": "selected_unambiguous_before_cpv_period_filters",
            "metric": identity("metric", definition, facts),
        },
        [
            "Data fitness for captured CPV/month contract-publication records only; "
            "no metric certification.",
            "CPV describes reported procurement objects, not company sectors; "
            "taxonomy is unchecked.",
            "Diagnostics precede CPV/month filters; "
            "overlapping cells are not distinct-record denominators.",
            "Provider status remains authoritative; "
            "no national coverage, source-current or market-absence claim.",
        ],
    )


def prepare_cpv_acceptance(dsn: str, request: CpvRequest, report: Path) -> PreparedCpvAcceptance:
    with raising(CpvAcceptanceError):
        check_command(dsn, report)
        check_request(request, CpvRequest, decode_cpv_request)
        fresh = reconstruct(
            report,
            MAX_RESULT_BYTES,
            lambda _: prepare_cpv_result(dsn, request),
            PreparedCpvReadout,
        )
        body, assessment = seal(
            lambda: _state(request, fresh, report.stem), limit=MAX_ACCEPTANCE_BYTES
        )
    return PreparedCpvAcceptance(body, assessment, report.stem)


def export_cpv_acceptance(
    dsn: str, request_file: Path, report: Path, output_directory: Path
) -> CpvAcceptanceExport:
    with raising(CpvAcceptanceError):
        request = read_request_file(request_file, output_directory, read_cpv_request)
        prepared = prepare_cpv_acceptance(dsn, request, report)
        digest = published(lambda: publish(output_directory, prepared.body))
    return CpvAcceptanceExport.of(digest, prepared)
