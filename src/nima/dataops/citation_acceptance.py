"""Reconstruct one citation subject before evaluating and privately publishing fitness."""

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import cast

from nima.analytics.citation_readout import prepare_citation_readout
from nima.analytics.citation_request import (
    CitationRequest,
    read_citation_request,
    validate_citation_request,
)
from nima.analytics.metric_readout import definition_hash
from nima.analytics.request import uuid_value
from nima.contracts import acceptance as policy
from nima.contracts.acceptance_history import LOOKUP_POLICY_SHA256, POLICY_SHA256
from nima.contracts.history import valid_digest
from nima.dataops.acceptance_files import AcceptanceError
from nima.dataops.data_fitness import (
    CHECKS,
    AcceptanceExport,
    PreparedAcceptance,
    Statement,
    check_command,
    fields,
    identity,
    load,
    number,
    pinned_policy,
    published,
    raising,
    read_request_file,
    reconstruct,
    refuse,
    requested,
    seal,
    text,
)
from nima.dataops.data_fitness import (
    MAX_ACCEPTANCE_BYTES as MAX_ACCEPTANCE_BYTES,
)
from nima.identity.artifacts import publish
from nima.semantics.citations import MAX_OUTPUT_BYTES, OUTCOMES, CitationResult

FORMAT = "nima-citation-acceptance-v1"
_VERSION = "nima-source-citations-v1"
_ROOT = (
    "version model request request_sha256 cohort_sha256 quality captures "
    "verified_pages evidence interpretation_limits"
)
_CAPTURE = (
    "collection_complete committed_page_count connector_version normalization_complete "
    "normalized_observations normalizer_version observed_from observed_to quarantined_count query "
    "query_sha256 reported_page_size reported_total_pages reported_total_records run_id source "
    "source_attribution status"
)
_PAGE = (
    "byte_length observed_at page_number quarantined_count raw_sha256 record_count "
    "run_id source source_ids"
)
_EVIDENCE = (
    "content_sha256 field_locations json_pointer normalizer_version observation_id observed_at "
    "page_number raw_sha256 record_index run_id selection source source_id"
)
_MODEL = (
    "model status matching selection lineage relation source_field reported_relation "
    "expected_target_type "
    "kimdis_normalizer diavgeia_normalizers outcomes scope sql_sha256"
)


class CitationAcceptanceError(AcceptanceError):
    """Retained citation exception API over the shared closed vocabulary."""


class PreparedCitationAcceptance(PreparedAcceptance):
    """Keeps this use's result distinct from every other use's."""


class CitationAcceptanceExport(AcceptanceExport):
    """Terminal summary of one published sidecar."""


@dataclass(frozen=True)
class _Rebuilt:
    body: bytes
    result: CitationResult


def _table(value: object, names: str) -> tuple[dict[str, object], ...]:
    if not isinstance(value, list):
        raise refuse()
    return tuple(fields(row, names) for row in value)


def _run(row: dict[str, object], request: CitationRequest) -> str:
    run = uuid_value(row["run_id"])
    source = "kimdis" if run in request.kimdis_run_ids else "diavgeia"
    if run not in request.run_ids or row["source"] != source:
        raise refuse()
    return str(run)


def _frame_metadata(
    pages: tuple[dict[str, object], ...],
    evidence: tuple[dict[str, object], ...],
    request: CitationRequest,
    lookup_runs: set[object],
) -> None:
    for row in (*pages, *evidence):
        _run(row, request)
        text(row["observed_at"])
        number(row["page_number"])
        if not valid_digest(row["raw_sha256"]):
            raise refuse()
    page_ids = set()
    for page in pages:
        key = (page["run_id"], page["page_number"])
        if key in page_ids or not isinstance(page["source_ids"], list):
            raise refuse()
        page_ids.add(key)
        for value in page["source_ids"]:
            text(value)
        for name in ("record_count", "quarantined_count", "byte_length"):
            number(page[name])
    ids = set()
    for row in evidence:
        value = number(row["observation_id"])
        if (
            not value
            or value in ids
            or not isinstance(row["field_locations"], dict)
            or not valid_digest(row["content_sha256"])
            or row["selection"]
            not in {
                "after_cutoff",
                "earlier_content",
                "ambiguous_candidate",
                "selected_content_observation",
            }
        ):
            raise refuse()
        ids.add(value)
        number(row["record_index"])
        for name in ("source_id", "normalizer_version"):
            text(row[name])
        if row["run_id"] in lookup_runs:
            if row["json_pointer"] != "" or row["record_index"] != 0:
                raise refuse()
        else:
            text(row["json_pointer"])


def _facts(
    request: CitationRequest, body: bytes, result: CitationResult
) -> tuple[policy.DatasetFacts, dict[str, object]]:
    document = fields(load(body), _ROOT)
    model = fields(document["model"], "definition definition_sha256 result")
    definition = fields(model["definition"], _MODEL)
    for name in _MODEL.split():
        if name in {"diavgeia_normalizers", "outcomes"}:
            items = definition[name]
            if not isinstance(items, list):
                raise refuse()
            for item in items:
                text(item)
        else:
            text(definition[name])
    if not isinstance(document["interpretation_limits"], list):
        raise refuse()
    for item in document["interpretation_limits"]:
        text(item)
    captures = _table(document["captures"], _CAPTURE)
    pages = _table(document["verified_pages"], _PAGE)
    evidence = _table(document["evidence"], _EVIDENCE)
    _frame_metadata(
        pages,
        evidence,
        request,
        {
            c["run_id"]
            for c in captures
            if (c["source"], c["connector_version"], c["normalizer_version"])
            == policy.EXACT_ADA_PROFILE
        },
    )
    quality = fields(
        document["quality"],
        "assertion coverage legal_identity metric_eligibility normalized_records "
        "raw_bytes source_current",
    )
    if (
        document["version"] != "nima-source-citations-v1"
        or document["request"] != request.semantic_payload()
        or document["request_sha256"] != request.request_sha256
        or not valid_digest(document["cohort_sha256"])
        or definition["model"] != "explicit_procurement_citations.v1"
        or definition["status"] not in {"draft", "reviewed", "certified"}
        or not valid_digest(definition["sql_sha256"])
        or definition_hash(definition) != model["definition_sha256"]
        or not isinstance(result, CitationResult)
        or result.payload() != model["result"]
        or set(result.outcome_counts) != set(OUTCOMES)
    ):
        raise refuse()
    ids = []
    bindings = []
    for capture in captures:
        run = uuid_value(_run(capture, request))
        expected = "kimdis" if run in request.kimdis_run_ids else "diavgeia"
        if (
            run not in request.run_ids
            or capture["source"] != expected
            or type(capture["collection_complete"]) is not bool
            or type(capture["normalization_complete"]) is not bool
        ):
            raise refuse()
        for name in ("committed_page_count", "normalized_observations", "quarantined_count"):
            number(capture[name])
        for name in ("reported_page_size", "reported_total_pages", "reported_total_records"):
            if capture[name] is not None:
                number(capture[name])
        for name in ("observed_from", "observed_to"):
            if capture[name] is not None:
                text(capture[name])
        attribution = fields(capture["source_attribution"], "documentation_url license statements")
        if (
            not isinstance(capture["query"], dict)
            or not valid_digest(capture["query_sha256"])
            or not isinstance(attribution["statements"], list)
        ):
            raise refuse()
        for value in attribution["statements"]:
            text(value)
        for name in ("documentation_url", "license"):
            text(attribution[name])
        text(capture["status"])
        ids.append(run)
        bindings.append(
            policy.RunBinding(
                expected,
                str(run),
                text(capture["connector_version"]),
                text(capture["normalizer_version"]),
            )
        )
    if sorted(ids) != list(request.run_ids):
        raise refuse()
    quarantined = sum(number(c["quarantined_count"]) for c in captures)
    complete = all(c["collection_complete"] and c["normalization_complete"] for c in captures)
    expected_quality = {
        "assertion": "reported_citation_only",
        "legal_identity": "not_established",
        "metric_eligibility": "not_assessed_v1_08",
        "source_current": "not_established",
        "normalized_records": "reconciled_with_sql_and_installed_source_adapter",
        "coverage": "selected_complete_captures"
        if complete and not quarantined
        else "partial_capture",
        "raw_bytes": "verified_against_archived_bytes" if pages else "no_admitted_pages",
    }
    if quality != expected_quality:
        raise refuse()
    selected = [s.versions[0] for s in result.sources if len(s.versions) == 1]
    counts = (
        policy.Count("observations", "observation", len(evidence)),
        policy.Count("pages", "page", len(pages)),
        policy.Count(
            "page_records", "reported_record", sum(number(p["record_count"]) for p in pages)
        ),
        policy.Count("quarantined", "quarantined_record", quarantined),
        policy.Count(
            "selected_records", "source_record", result.records - len(result.source_ambiguous_ids)
        ),
        policy.Count("ambiguous_records", "source_record", len(result.source_ambiguous_ids)),
        policy.Count("unknown_reference_lists", "source_record", len(result.unknown_reference_ids)),
        policy.Count(
            "unresolved_citations", "citation", number(result.outcome_counts["unresolved"])
        ),
        policy.Count(
            "ambiguous_targets", "citation", number(result.outcome_counts["target_ambiguous"])
        ),
        policy.Count(
            "unknown_target_types",
            "citation",
            number(result.outcome_counts["target_type_unknown"]),
        ),
        policy.Count(
            "mismatched_target_types",
            "citation",
            number(result.outcome_counts["target_type_mismatch"]),
        ),
        policy.Count(
            "unknown_cancellations", "source_record", sum(v.cancelled is None for v in selected)
        ),
        policy.Count(
            "cancelled_records", "source_record", sum(v.cancelled is True for v in selected)
        ),
        policy.Count(
            "revoked_targets",
            "citation",
            sum(
                len(e.target_versions) == 1 and e.target_versions[0].decision_status == "REVOKED"
                for e in result.edges
            ),
        ),
    )
    completeness = (
        ("failed", "quarantined_records")
        if quarantined
        else (("passed", "ok") if complete else ("failed", "incomplete_capture"))
    )
    checks = tuple(
        policy.CheckResult(c, *completeness)
        if c == "capture_completeness"
        else policy.CheckResult(c, "not_applicable", "not_required_for_use")
        if c == "comparability"
        else policy.CheckResult(c, "passed", "ok")
        for c in CHECKS
    )
    facts = policy.DatasetFacts(
        policy.DatasetBinding(
            "citations",
            request.request_sha256,
            cast(str, document["cohort_sha256"]),
            request.observation_cutoff,
            tuple(sorted(bindings, key=lambda r: r.run_id)),
            model["definition_sha256"],
            cast(str, definition["sql_sha256"]),
        ),
        result.status,
        checks,
        counts,
    )
    return facts, definition


def _state(request: CitationRequest, fresh: _Rebuilt, subject: str) -> Statement:
    facts, model = _facts(request, fresh.body, fresh.result)
    metadata = policy.citation_definition(facts.binding.runs)
    rules = pinned_policy(
        metadata, LOOKUP_POLICY_SHA256 if metadata["version"] == "1.2.0" else POLICY_SHA256
    )
    return Statement(
        FORMAT,
        rules,
        facts,
        {
            "version": _VERSION,
            "artifact_sha256": subject,
            "request": request.semantic_payload(),
            "cohort_sha256": facts.binding.cohort_sha256,
            "run_profiles": [asdict(r) for r in facts.binding.runs],
            "evidence_scope": "all_admitted_pages",
            "raw_bytes": "verified_against_archived_bytes"
            if any(c.name == "pages" and c.value for c in facts.counts)
            else "no_admitted_pages",
            "model": identity("model", model, facts),
        },
        [
            "Data fitness for citation inspection only; no numeric-use approval or certification.",
            "A reported citation establishes no legal identity, validity, payment "
            "or economic equivalence.",
            "Verification concerns inspected bytes and a captured cohort, "
            "not future availability or source truth.",
        ],
        extra_limitations=frozenset({"partial_capture", "capture_completeness_unknown"}),
    )


def prepare_citation_acceptance(
    dsn: str, request: CitationRequest, report: Path
) -> PreparedCitationAcceptance:
    """One reconstruction per call; a previous sidecar is never used as a cached pass."""
    with raising(CitationAcceptanceError):
        check_command(dsn, report)
        requested(lambda: validate_citation_request(request))
        fresh = reconstruct(
            report,
            MAX_OUTPUT_BYTES,
            lambda _: _Rebuilt(*requested(lambda: prepare_citation_readout(dsn, request))),
            _Rebuilt,
        )
        body, assessment = seal(
            lambda: _state(request, fresh, report.stem), limit=MAX_ACCEPTANCE_BYTES
        )
    return PreparedCitationAcceptance(body, assessment, report.stem)


def export_citation_acceptance(
    dsn: str, request_file: Path, report: Path, output_directory: Path
) -> CitationAcceptanceExport:
    with raising(CitationAcceptanceError):
        request = read_request_file(request_file, output_directory, read_citation_request)
        prepared = prepare_citation_acceptance(dsn, request, report)
        digest = published(lambda: publish(output_directory, prepared.body))
    return CitationAcceptanceExport.of(digest, prepared)
