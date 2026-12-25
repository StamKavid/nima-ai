"""U3 fitness over one fresh buyer preparation; no source requests or journal writes."""

from dataclasses import asdict
from pathlib import Path

from nima.analytics.buyer_readout import PreparedBuyerReadout, prepare_buyer_result
from nima.analytics.buyer_request import BuyerRequest, decode_buyer_request, read_buyer_request
from nima.analytics.metric_readout import cohort_hash, selection_label
from nima.analytics.result import MAX_RESULT_BYTES, ReadoutError
from nima.contracts import acceptance as policy
from nima.contracts.acceptance_history import POLICY_SHA256
from nima.contracts.u3_profiles import resolve_profile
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
    MAX_ACCEPTANCE_BYTES,
    AcceptanceExport,
    PreparedAcceptance,
    Statement,
    check_command,
    identity,
    load,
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
from nima.identity.artifacts import encode, publish
from nima.semantics.buyer_concentration import MetricResult, RecordDecision, Share, SupplierCount
from nima.semantics.parties import buyer_key
from nima.semantics.selection import select_latest

FORMAT = "nima-buyer-acceptance-v1"
_VERSION = "nima-buyer-concentration-v1"
_STATUSES = frozenset(
    {
        "empty_capture",
        "no_observations_before_cutoff",
        "observed_concentration",
        "buyer_records_unresolved",
        "selection_unresolved",
        "no_observed_buyer_records",
    }
)


class BuyerAcceptanceError(AcceptanceError):
    """Closed reasons without source values, selections or paths."""


class PreparedBuyerAcceptance(PreparedAcceptance):
    """Keeps this use's result distinct from every other use's."""


class BuyerAcceptanceExport(AcceptanceExport):
    """Terminal summary of one published sidecar."""


def _share(value: Share | None, numerator: int | None, denominator: int) -> None:
    if numerator is None:
        if value is not None:
            raise refuse()
    elif not isinstance(value, Share) or (number(value.numerator), number(value.denominator)) != (
        numerator,
        denominator,
    ):
        raise refuse()


def _metric_counts(
    request: BuyerRequest, prepared: PreparedBuyerReadout
) -> tuple[policy.Count, ...]:
    result = prepared.metric
    selections = select_latest(prepared.observations, request.observation_cutoff)
    current = {s.source_id: s for s in selections if not s.ambiguous}
    wanted = buyer_key(request.buyer)
    if (
        not isinstance(result.records, tuple)
        or result.buyer_key != wanted
        or result.ambiguous_source_ids != tuple(s.source_id for s in selections if s.ambiguous)
        or tuple(r.source_id for r in result.records)
        != tuple(k for k, s in current.items() if buyer_key(s.chosen.buyer_key) == wanted)
    ):
        raise refuse()
    by_supplier: dict[str, list[RecordDecision]] = {}
    for record in result.records:
        selected = current[record.source_id]
        if (
            record.version_hashes != tuple(sorted(selected.versions))
            or record.observation_ids != tuple(sorted(o.observation_id for o in selected.current))
            or record.cancelled is not selected.chosen.cancelled
            or (record.cancelled is not None and type(record.cancelled) is not bool)
            or record.resolution
            not in {"resolved", "unknown_suppliers", "empty_suppliers", "no_eligible_supplier"}
            or not isinstance(record.supplier_keys, tuple)
            or record.supplier_keys != tuple(sorted(set(record.supplier_keys)))
            or bool(record.supplier_keys) != (record.resolution == "resolved")
        ):
            raise refuse()
        number(record.ineligible_occurrences)
        for key in record.supplier_keys:
            text(key)
            by_supplier.setdefault(key, []).append(record)
    resolved = tuple(r for r in result.records if r.resolution == "resolved")
    for value in (
        result.buyer_records,
        result.resolved_records,
        result.unresolved_records,
        result.distinct_suppliers,
        result.participation_total,
        result.joint_records,
    ):
        number(value)
    if (
        result.buyer_records != len(result.records)
        or result.resolved_records != len(resolved)
        or result.unresolved_records != len(result.records) - len(resolved)
        or result.partial_source_ids
        != tuple(r.source_id for r in resolved if r.ineligible_occurrences > 0)
        or result.joint_records != sum(len(r.supplier_keys) >= 2 for r in resolved)
        or result.participation_total != sum(len(r.supplier_keys) for r in resolved)
        or result.distinct_suppliers != len(by_supplier)
        or not isinstance(result.suppliers, tuple)
    ):
        raise refuse()
    expected_suppliers = tuple(
        SupplierCount(
            key,
            len(rows),
            tuple(r.source_id for r in rows),
            sum(r.cancelled is True for r in rows),
            sum(r.cancelled is None for r in rows),
        )
        for key, rows in sorted(by_supplier.items(), key=lambda item: (-len(item[1]), item[0]))
    )
    for supplier in result.suppliers:
        for value in (
            supplier.record_count,
            supplier.cancelled_count,
            supplier.unknown_cancellation_count,
        ):
            number(value)
    if result.suppliers != expected_suppliers:
        raise refuse()
    top = result.suppliers[0].record_count if result.suppliers else None
    if result.top_record_count is not None:
        number(result.top_record_count)
    if result.top_record_count != top or result.top_supplier_keys != tuple(
        s.supplier_key for s in result.suppliers if s.record_count == top
    ):
        raise refuse()
    _share(result.top_share, top, len(resolved))
    _share(
        result.unresolved_share,
        result.unresolved_records if result.records else None,
        len(result.records),
    )
    return (
        policy.Count("selected_records", "source_record", len(current)),
        policy.Count("ambiguous_records", "source_record", len(result.ambiguous_source_ids)),
        policy.Count("buyer_records", "source_record", result.buyer_records),
        policy.Count("resolved_records", "source_record", result.resolved_records),
        policy.Count("unresolved_suppliers", "source_record", result.unresolved_records),
        policy.Count("partial_suppliers", "source_record", len(result.partial_source_ids)),
        policy.Count("joint_records", "source_record", result.joint_records),
        policy.Count("supplier_participations", "participation", result.participation_total),
        policy.Count(
            "unknown_cancellations",
            "source_record",
            sum(r.cancelled is None for r in result.records),
        ),
        policy.Count(
            "cancelled_records", "source_record", sum(r.cancelled is True for r in result.records)
        ),
    )


def _facts(
    request: BuyerRequest, prepared: PreparedBuyerReadout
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
        metric="buyer_supplier_record_concentration.v1",
        definition="metric status source normalizer buyer supplier measure denominator unresolved "
        "ties revision cancellation identity sql_sha256",
        statuses=_STATUSES,
    )
    body = report.body
    for value in report.definition.values():
        text(value)
    quality = {
        "raw_bytes": "verified_against_archived_bytes",
        "projection": "reconciled_against_archived_records",
        "identity": "reported_identifier_only",
        "coverage": "selected_complete_runs_only",
        "source_current": "not_established",
        "lineage": "record_to_original_not_field_level",
    }
    if body["cohort_sha256"] != cohort_hash(cohort.document) or body["quality"] != quality:
        raise refuse()
    check_pages(body["verified_pages"], cohort, prepared.pages)
    check_ids([o.observation_id for o in prepared.observations], cohort.records)
    for observation, record in zip(prepared.observations, cohort.records, strict=True):
        if (record["source_id"], record["normalizer_version"], record["content_sha256"]) != (
            observation.source_id,
            observation.normalizer_version,
            observation.content_sha256,
        ):
            raise refuse()
    evidence = rows(body["evidence"])
    counts = _metric_counts(request, prepared)
    decisions = {r.source_id: r for r in result.records}
    cited_sources = set(decisions) | set(result.ambiguous_source_ids)
    selected_evidence = tuple(o for o in prepared.observations if o.source_id in cited_sources)
    if tuple(number(r["observation_id"]) for r in evidence) != tuple(
        o.observation_id for o in selected_evidence
    ):
        raise refuse()
    record_by_id = {r["observation_id"]: r for r in cohort.records}
    pages = page_keys(cohort)
    for observation, cited in zip(selected_evidence, evidence, strict=True):
        record = record_by_id[observation.observation_id]
        decision = decisions.get(observation.source_id)
        check_citation(record, cited, pages)
        if (
            cited["observed_at"] != observation.observed_at.isoformat()
            or cited["reported_buyer_key"] != observation.buyer_key
            or cited["cancelled"] is not observation.cancelled
            or encode(cited["reported_suppliers"])
            != encode(
                None
                if observation.suppliers is None
                else [asdict(s) for s in observation.suppliers]
            )
            or cited["resolution"] != (None if decision is None else decision.resolution)
            or cited["selection"]
            != (
                "ambiguous_source"
                if decision is None
                else selection_label(observation.observation_id, (decision.observation_ids, False))
            )
        ):
            raise refuse()
    facts = single_capture_facts(
        "U3",
        report,
        body["cohort_sha256"],
        request.observation_cutoff,
        run_bindings(cohort, request.run_ids),
        result.status,
        (*capture_counts(cohort), *counts),
    )
    return facts, report.definition


def _state(request: BuyerRequest, prepared: PreparedBuyerReadout, subject: str) -> Statement:
    # The rebuilt body equals the private report, so this is the profile it was rebuilt with.
    profile = resolve_profile(load(prepared.body))
    rules = pinned_policy(profile.policy(), profile.policy_sha256)
    facts, definition = _facts(request, prepared)
    if encode(definition) != encode(profile.metric()) or any(
        (r.source, r.connector_version, r.normalizer_version) != profile.source_profile
        for r in facts.binding.runs
    ):
        raise refuse()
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
            "diagnostic_scope": {
                "cohort": "latest_selection_before_buyer_filter",
                "buyer": "unambiguous_selected_buyer_records",
            },
            "metric": identity("metric", definition, facts),
        },
        [
            "Data fitness for captured buyer-supplier record participation only; "
            "no metric certification.",
            "Cohort coverage precedes buyer filtering; supplier participations overlap.",
            "Reported identifiers establish no legal identity, spending or market share.",
            "Provider status remains authoritative; no source-current or market-absence claim.",
        ],
        profile=profile,
    )


def _rebuild(dsn: str, request: BuyerRequest, original: bytes) -> PreparedBuyerReadout:
    try:
        return prepare_buyer_result(dsn, request, resolve_profile(load(original)))
    except ReadoutError:
        raise
    except (ValueError, TypeError, KeyError, RecursionError):
        raise refuse() from None


def prepare_buyer_acceptance(
    dsn: str, request: BuyerRequest, report: Path
) -> PreparedBuyerAcceptance:
    with raising(BuyerAcceptanceError):
        check_command(dsn, report)
        check_request(request, BuyerRequest, decode_buyer_request)
        fresh = reconstruct(
            report,
            MAX_RESULT_BYTES,
            lambda original: _rebuild(dsn, request, original),
            PreparedBuyerReadout,
        )
        body, assessment = seal(
            lambda: _state(request, fresh, report.stem), limit=MAX_ACCEPTANCE_BYTES
        )
    return PreparedBuyerAcceptance(body, assessment, report.stem)


def export_buyer_acceptance(
    dsn: str, request_file: Path, report: Path, output_directory: Path
) -> BuyerAcceptanceExport:
    with raising(BuyerAcceptanceError):
        request = read_request_file(request_file, output_directory, read_buyer_request)
        prepared = prepare_buyer_acceptance(dsn, request, report)
        digest = published(lambda: publish(output_directory, prepared.body))
    return BuyerAcceptanceExport(
        digest, prepared.subject_sha256, prepared.assessment.status, POLICY_SHA256
    )
