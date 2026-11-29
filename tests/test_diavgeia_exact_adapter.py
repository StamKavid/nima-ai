"""An explicit target is one original object, never an invented search response."""

import hashlib
import json
from urllib.parse import quote

import pytest

from nima.sources.base import QueryPayload, SourcePageError, SourceRequestError, checked_request
from nima.sources.diavgeia_commitments import CommitmentAdapter, CommitmentQuery
from nima.sources.diavgeia_exact import CommitmentLookupAdapter, CommitmentLookupQuery
from nima.sources.registry import adapter_for, adapter_from_run
from tests.diavgeia_samples import commitment, decision, search_page

ADA = "ΑΒΓΔΕ-ΖΗ1"


def body(**changes: object) -> bytes:
    row = decision(ADA, decisionTypeId="Β.1.3")
    row.update(changes)
    return json.dumps(row, ensure_ascii=False).encode()


def test_exact_target_has_closed_query_and_one_percent_encoded_request() -> None:
    query = CommitmentLookupQuery(ADA)
    adapter = CommitmentLookupAdapter(query)
    assert query.payload() == {"ada": ADA, "decisionType": "Β.1.3"}
    assert adapter_for("diavgeia-commitment-lookup", query).query_payload() == query.payload()
    assert (
        adapter_from_run(adapter.connector_version, query.payload()).query_payload()
        == query.payload()
    )
    request = checked_request(adapter, 0)
    assert request.method == "GET" and request.params == {} and request.json is None
    assert (
        request.url == "https://diavgeia.gov.gr/opendata/decisions/" + quote(ADA, safe="") + ".json"
    )
    assert request.accept == "application/json"
    assert adapter.connector_version == "diavgeia-commitment-lookup-v1"
    assert adapter.normalizer_version == "diavgeia-commitment-v1"


def test_original_object_has_root_pointer_and_same_normalization_as_search() -> None:
    row = decision(ADA, decisionTypeId="Β.1.3", extraFieldValues=commitment("123.40"))
    raw = search_page(0, 1, 100, [row])
    direct = raw[raw.index(b'"decisions": [') + len(b'"decisions": [') : -2]
    search = CommitmentAdapter(CommitmentQuery("99999", "2026-01-01", "2026-01-02"))
    old = search.normalize_page(raw)
    new = CommitmentLookupAdapter(CommitmentLookupQuery(ADA)).normalize_page(direct)
    assert new.records[0].normalized == old.records[0].normalized
    assert new.records[0].content_sha256 == old.records[0].content_sha256
    assert new.records[0].evidence_pointer == "" and new.records[0].index == 0
    assert new.response_sha256 == hashlib.sha256(direct).hexdigest()
    assert (new.number, new.size, new.total_records, new.total_pages, new.last) == (
        0,
        1,
        1,
        1,
        True,
    )
    assert new.record_count == 1 and new.source_ids == ("diavgeia:" + ADA,)


def test_wrong_target_cannot_become_an_observation() -> None:
    adapter = CommitmentLookupAdapter(CommitmentLookupQuery("ΩΨΧΦΥ-ΤΣ2"))
    with pytest.raises(SourcePageError):
        adapter.normalize_page(body())


@pytest.mark.parametrize(
    "ada", ["", "a b", "../A", "A/B", "A?B", "A%2FB", "A\nB", "x" * 65, None, True]
)
def test_unsafe_identifiers_never_form_a_request(ada: str) -> None:
    with pytest.raises(ValueError):
        CommitmentLookupQuery(ada)


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"ada": 5},
        {"ada": ADA},
        {"ada": ADA, "decisionType": "Δ.2.2"},
        {"ada": ADA, "decisionType": "Β.1.3", "url": "https://example.invalid/"},
        {"ada": "../A", "decisionType": "Β.1.3"},
    ],
)
def test_saved_payload_is_closed_for_direct_and_registry_construction(
    payload: dict[str, object],
) -> None:
    with pytest.raises(ValueError):
        CommitmentLookupAdapter.from_payload(payload)
    with pytest.raises(ValueError):
        adapter_for("diavgeia-commitment-lookup", QueryPayload(payload))


def test_query_copies_do_not_change_the_bound_target_and_unbound_adapter_fails() -> None:
    payload = CommitmentLookupQuery(ADA).payload()
    adapter = CommitmentLookupAdapter.from_payload(payload)
    payload["ada"] = "OTHER-1"
    adapter.query_payload()["ada"] = "OTHER-2"
    assert adapter.query_payload()["ada"] == ADA
    unbound = adapter_for("diavgeia-commitment-lookup")
    with pytest.raises(ValueError, match="without a query"):
        unbound.request_for(0)
    with pytest.raises(ValueError, match="without a query"):
        unbound.normalize_page(body())


@pytest.mark.parametrize("page", [-1, 1, True, 0.0])
def test_single_target_has_no_second_page(page: int) -> None:
    with pytest.raises(SourceRequestError):
        CommitmentLookupAdapter(CommitmentLookupQuery(ADA)).request_for(page)


@pytest.mark.parametrize(
    "raw",
    [
        b"[]",
        b"null",
        b"not json",
        b"\xff",
        b'{"ada":"A","ada":"B"}',
        b'{"ada":NaN}',
        b'{"decisions":[]}',
        b'{"ada":"OTHER-1"}',
    ],
)
def test_unusable_root_and_mismatched_identity_fail_closed(raw: bytes) -> None:
    with pytest.raises(SourcePageError):
        CommitmentLookupAdapter(CommitmentLookupQuery(ADA)).normalize_page(raw)


@pytest.mark.parametrize(
    ("fields", "reason"),
    [
        ({"decisionTypeId": "Δ.2.2"}, "unsupported_decision_type"),
        ({"decisionTypeId": None}, "unsupported_decision_type"),
        ({"status": "private-source-sentinel"}, "unsupported_status"),
        ({"status": []}, "unsupported_status"),
        ({"versionId": None}, "invalid_version_id"),
        ({"privateData": "private-source-sentinel"}, "invalid_private_data"),
        ({"issueDate": True}, "invalid_timestamp"),
    ],
)
def test_bad_record_is_quarantined_with_real_root_and_no_echo(
    fields: dict[str, object], reason: str
) -> None:
    page = CommitmentLookupAdapter(CommitmentLookupQuery(ADA)).normalize_page(body(**fields))
    assert not page.records and len(page.issues) == 1
    assert (page.issues[0].index, page.issues[0].evidence_pointer, page.issues[0].reason) == (
        0,
        "",
        reason,
    )
    assert page.source_ids == ("diavgeia:" + ADA,) and len(page.record_hashes) == 1


@pytest.mark.parametrize("status", ["PUBLISHED", "PENDING_REVOCATION", "REVOKED"])
def test_status_versions_dates_and_private_data_are_preserved_without_person_projection(
    status: str,
) -> None:
    raw = body(
        status=status,
        privateData=True,
        correctedVersionId="replacement-v2",
        subject="PRIVATE NAME",
        extraFieldValues={
            "amountWithVAT": 42,
            "amountWithKae": [{"sponsorAFMName": {"afm": "000000000", "name": "PRIVATE NAME"}}],
        },
    )
    page = CommitmentLookupAdapter(CommitmentLookupQuery(ADA)).normalize_page(raw)
    record = page.records[0].normalized
    assert record["status"] == status and record["corrected_version_id"] == "replacement-v2"
    assert record["issue_timestamp_ms"] != record["submission_timestamp_ms"]
    assert record["private_data"] is True and record["supplier_count"] == 1
    assert record["amount_with_vat"] == "42"
    assert "PRIVATE NAME" not in json.dumps(dict(record)) and "000000000" not in json.dumps(
        dict(record)
    )


def test_body_limit_and_canonical_depth_apply_before_any_normalized_output() -> None:
    adapter = CommitmentLookupAdapter(CommitmentLookupQuery(ADA))
    raw = body()
    assert adapter.normalize_page(raw, max_bytes=len(raw)).records
    with pytest.raises(SourcePageError):
        adapter.normalize_page(raw, max_bytes=len(raw) - 1)
    nested: object = 1
    for _ in range(70):
        nested = [nested]
    with pytest.raises(SourcePageError):
        adapter.normalize_page(body(untrusted_extra=nested))
