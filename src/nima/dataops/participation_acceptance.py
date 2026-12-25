"""U1 fitness over one fresh verified readout; no source requests or journal writes."""

from dataclasses import asdict
from pathlib import Path

from nima.analytics.export import PreparedReadout, prepare_readout
from nima.analytics.request import ReadoutRequest, decode_request, read_request
from nima.analytics.result import MAX_RESULT_BYTES
from nima.analytics.snapshot import ReadoutSnapshot
from nima.contracts import acceptance as policy
from nima.contracts.history import valid_digest
from nima.dataops.acceptance_files import AcceptanceError
from nima.dataops.captured_report import (
    capture_counts,
    check_ids,
    check_pages,
    check_request,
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
    fields,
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
    texts,
)
from nima.identity.artifacts import encode, publish
from nima.semantics.participation import MetricResult

FORMAT = "nima-participation-acceptance-v1"
_VERSION = "nima-supplier-buyers-v1"
_STATUSES = frozenset(
    {
        "empty_capture",
        "no_observations_before_cutoff",
        "observed_participation",
        "selection_unresolved",
        "no_observed_participation",
    }
)


class ParticipationAcceptanceError(AcceptanceError):
    """Fixed closed reasons; supplier selections never enter terminal errors."""


class PreparedParticipationAcceptance(PreparedAcceptance):
    """Keeps this use's result distinct from every other use's."""


class ParticipationAcceptanceExport(AcceptanceExport):
    """Terminal summary of one published sidecar."""


def _facts(
    request: ReadoutRequest, prepared: PreparedReadout
) -> tuple[policy.DatasetFacts, dict[str, object]]:
    snap = prepared.snapshot
    if not isinstance(snap, ReadoutSnapshot) or not isinstance(snap.metric, MetricResult):
        raise refuse()
    result = snap.metric
    cohort = read_cohort(snap.document_json)
    report = read_report(
        prepared.body,
        request,
        result,
        version=_VERSION,
        root="version source metric request request_sha256 snapshot_sha256 quality "
        "interpretation_limits coverage evidence",
        metric="captured_contract_record_count.v1",
        definition="metric status source connector normalizer projection country "
        "country_aliases trim tax_id buyer_key revision grain cancellation identity sql_sha256",
        statuses=_STATUSES,
    )
    body = report.body
    for name, value in report.definition.items():
        if name == "country_aliases":
            texts(value)
        else:
            text(value)
    coverage = fields(
        body["coverage"],
        "runs pages observation_count source_record_count version_count raw_object_count "
        "verified_raw_bytes first_page_observed_at last_page_observed_at",
    )
    expected_quality = {
        "raw_bytes": "verified_against_archived_bytes",
        "projection": "reconciled_against_archived_records",
        "identity": "reported_identifier_only",
        "coverage": "selected_complete_runs_only",
        "source_current": "not_established",
        "legal_identity": "not_verified",
        "lineage": "record_to_original_not_field_level",
    }
    if (
        not valid_digest(snap.input_sha256)
        or body["snapshot_sha256"] != snap.input_sha256
        or encode(coverage["runs"]) != encode(cohort.runs)
        or number(coverage["observation_count"]) != len(snap.observations)
        or body["quality"] != expected_quality
    ):
        raise refuse()
    check_pages(coverage["pages"], cohort)
    check_ids([o.observation_id for o in snap.observations], cohort.records, rows(body["evidence"]))
    runs = run_bindings(cohort, request.run_ids)
    for name in ("source_record_count", "version_count", "raw_object_count", "verified_raw_bytes"):
        number(coverage[name])
    for name in ("first_page_observed_at", "last_page_observed_at"):
        text(coverage[name])
    ids = []
    for record in result.records:
        ids.append(text(record.source_id))
        if any(
            type(v) is not bool
            for v in (record.ambiguous, record.unknown_suppliers, record.unassessed)
        ):
            raise refuse()
    if len(ids) != len(set(ids)) or result.ambiguous_source_ids != tuple(
        r.source_id for r in result.records if r.ambiguous
    ):
        raise refuse()
    selected = tuple(r for r in result.records if not r.ambiguous)
    counts = (
        *capture_counts(cohort),
        policy.Count("selected_records", "source_record", len(selected)),
        policy.Count("ambiguous_records", "source_record", len(result.ambiguous_source_ids)),
        policy.Count(
            "unknown_suppliers",
            "source_record",
            sum(r.unknown_suppliers or r.unassessed for r in selected),
        ),
        policy.Count("unassigned_buyers", "source_record", len(result.unassigned_source_ids)),
        policy.Count(
            "invalid_supplier_occurrences",
            "supplier_occurrence",
            number(result.invalid_supplier_count),
        ),
        policy.Count(
            "unknown_cancellations", "source_record", number(result.unknown_cancellation_count)
        ),
        policy.Count("cancelled_records", "source_record", number(result.cancelled_count)),
    )
    facts = single_capture_facts(
        "U1",
        report,
        snap.input_sha256,
        request.observation_cutoff,
        runs,
        result.status,
        counts,
    )
    return facts, report.definition


def _state(request: ReadoutRequest, prepared: PreparedReadout, subject: str) -> Statement:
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
            "snapshot_sha256": facts.binding.cohort_sha256,
            "observation_cutoff": request.observation_cutoff.isoformat(),
            "run_profiles": [asdict(r) for r in facts.binding.runs],
            "evidence_scope": "all_admitted_pages",
            "metric": identity("metric", definition, facts),
        },
        [
            "Data fitness for captured supplier-buyer records only; no metric certification.",
            "Provider status remains authoritative for unresolved or empty results; "
            "no market-absence claim.",
            "Reported identifiers establish no legal identity or paid spending; "
            "verification concerns inspected evidence only.",
        ],
    )


def prepare_participation_acceptance(
    dsn: str, request: ReadoutRequest, report: Path
) -> PreparedParticipationAcceptance:
    with raising(ParticipationAcceptanceError):
        check_command(dsn, report)
        check_request(request, ReadoutRequest, decode_request)
        fresh = reconstruct(
            report, MAX_RESULT_BYTES, lambda _: prepare_readout(dsn, request), PreparedReadout
        )
        body, assessment = seal(
            lambda: _state(request, fresh, report.stem), limit=MAX_ACCEPTANCE_BYTES
        )
    return PreparedParticipationAcceptance(body, assessment, report.stem)


def export_participation_acceptance(
    dsn: str, request_file: Path, report: Path, output_directory: Path
) -> ParticipationAcceptanceExport:
    with raising(ParticipationAcceptanceError):
        request = read_request_file(request_file, output_directory, read_request)
        prepared = prepare_participation_acceptance(dsn, request, report)
        digest = published(lambda: publish(output_directory, prepared.body))
    return ParticipationAcceptanceExport.of(digest, prepared)
