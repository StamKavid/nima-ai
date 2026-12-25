"""Exact lookup uses the unchanged engine with synthetic HTTP and owned PostgreSQL."""

import hashlib
import json
import shutil
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

import httpx
import psycopg
import pytest

from nima.__main__ import main
from nima.analytics.citation_readout import prepare_citation_readout
from nima.collection.collector import collect
from nima.collection.resume import resume
from nima.dataops.citation_acceptance import prepare_citation_acceptance
from nima.dataops.citation_acceptance_history import record_citation_acceptance
from nima.dataops.replay import ReplayError, prepare_replay
from nima.ingestion.archive import Archive
from nima.ingestion.config import Limits, Summary
from nima.sources.diavgeia_commitments import CommitmentAdapter, CommitmentQuery
from nima.sources.diavgeia_exact import CommitmentLookupAdapter, CommitmentLookupQuery
from nima.sources.registry import adapter_from_run
from nima.storage.postgres import migrate
from tests.diavgeia_samples import decision, search_page
from tests.test_acceptance_history_store import journal_role
from tests.test_analytics_snapshot import reader, state
from tests.test_citation_acceptance import subject
from tests.test_citation_acceptance_native import request_file
from tests.test_citation_cohort import seed
from tests.test_collection import Clock
from tests.test_diavgeia_exact_adapter import ADA, body
from tests.test_replay_sources import replay_args


def collect_one(dsn: str, root: Path, raw: bytes, *, status: int = 200, ada: str = ADA) -> Summary:
    adapter = CommitmentLookupAdapter(CommitmentLookupQuery(ada))
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        assert str(request.url) == adapter.provenance.endpoint
        assert not request.url.params and request.method == "GET"
        return httpx.Response(status, content=raw, headers={"location": "https://example.invalid/"})

    with httpx.Client(transport=httpx.MockTransport(handle), follow_redirects=False) as client:
        result = collect(
            None,
            Limits(max_pages=1, max_attempts=1),
            Archive(root),
            client=client,
            database_dsn=dsn,
            adapter=adapter,
            clock=Clock(),
        )
    assert len(seen) == 1
    digest = hashlib.sha256(raw).hexdigest()
    assert Archive(root).read(digest, max_bytes=len(raw)) == raw
    return result


def test_native_lookup_replay_preserves_root_bytes_and_relocates_with_narrow_reader(
    pg_dsn: str,
    tmp_path: Path,
) -> None:
    migrate(pg_dsn)
    raw = body()
    root = tmp_path / "raw"
    result = collect_one(pg_dsn, root, raw)
    assert (
        result.status == "complete" and result.collection_complete and result.normalization_complete
    )
    assert (result.pages, result.records, result.normalized, result.expected_records) == (
        1,
        1,
        1,
        1,
    )
    run = UUID(result.run_id)
    adapter = adapter_from_run(
        "diavgeia-commitment-lookup-v1", CommitmentLookupQuery(ADA).payload()
    )
    rows = [
        json.loads(line)
        for line in (root / "runs" / result.run_id / "normalized.jsonl").read_text().splitlines()
    ]
    assert rows[0]["evidence"] == {
        "response_sha256": hashlib.sha256(raw).hexdigest(),
        "json_pointer": "",
    }
    before = state(pg_dsn)
    with reader(pg_dsn) as (dsn, _):
        first, counts = prepare_replay(dsn, run, root, adapter.normalizer_version, adapter)
        again, _ = prepare_replay(dsn, run, root, adapter.normalizer_version, adapter)
        assert first == again and counts.normalized_count == 1
        record = json.loads(first)["pages"][0]["records"][0]
        assert record["json_pointer"] == "" and record["normalized"]["ada"] == ADA
        moved = tmp_path / "moved"
        shutil.move(root, moved)
        relocated, _ = prepare_replay(dsn, run, moved, adapter.normalizer_version, adapter)
        assert relocated == first
        digest = hashlib.sha256(raw).hexdigest()
        (moved / "objects" / digest[:2] / (digest + ".body")).unlink()
        with pytest.raises(ReplayError, match="replay_evidence"):
            prepare_replay(dsn, run, moved, adapter.normalizer_version, adapter)
    assert state(pg_dsn) == before


def test_repeated_source_versions_reuse_content_but_keep_each_observation(
    pg_dsn: str,
    tmp_path: Path,
) -> None:
    migrate(pg_dsn)
    results = [
        collect_one(pg_dsn, tmp_path / str(i), body(versionId=v))
        for i, v in enumerate(("v1", "v2", "v1"))
    ]
    with psycopg.connect(pg_dsn) as connection:
        assert connection.execute("SELECT count(*) FROM nima.record_versions").fetchone() == (2,)
        assert connection.execute("SELECT count(*) FROM nima.observations").fetchone() == (3,)
        assert connection.execute("SELECT count(*) FROM nima.outbox").fetchone() == (3,)
    with httpx.Client(
        transport=httpx.MockTransport(lambda _: pytest.fail("Completed resume made HTTP"))
    ) as client:
        resumed = resume(pg_dsn, UUID(results[0].run_id), client=client, clock=Clock())
    assert resumed.status == "complete" and resumed.records == 1
    with psycopg.connect(pg_dsn) as connection:
        assert connection.execute("SELECT count(*) FROM nima.observations").fetchone() == (3,)


@pytest.mark.parametrize("raw", [body(privateData="invalid"), body(decisionTypeId="Δ.2.2")])
def test_quarantined_lookup_keeps_evidence_without_a_version_or_outbox(
    pg_dsn: str,
    tmp_path: Path,
    raw: bytes,
) -> None:
    migrate(pg_dsn)
    result = collect_one(pg_dsn, tmp_path / "raw", raw)
    assert result.status == "quarantined" and result.collection_complete
    assert not result.normalization_complete and result.quarantined == 1
    with psycopg.connect(pg_dsn) as connection:
        assert connection.execute("SELECT count(*) FROM nima.record_versions").fetchone() == (0,)
        assert connection.execute("SELECT count(*) FROM nima.outbox").fetchone() == (0,)
        assert connection.execute("SELECT count(*) FROM nima.quarantine").fetchone() == (1,)


@pytest.mark.parametrize("status", [302, 404, 503])
def test_non_success_is_archived_once_without_an_observation(
    pg_dsn: str,
    tmp_path: Path,
    status: int,
) -> None:
    migrate(pg_dsn)
    result = collect_one(pg_dsn, tmp_path / "raw", b"failure-evidence", status=status)
    assert result.status == "failed" and not result.collection_complete
    assert result.pages == result.records == 0 and result.attempts == 1
    with psycopg.connect(pg_dsn) as connection:
        assert connection.execute("SELECT count(*) FROM nima.observations").fetchone() == (0,)


def test_exact_lookup_resolves_citation_with_root_evidence_and_versioned_policy(
    pg_dsn: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    legacy = seed(pg_dsn, tmp_path / "legacy")
    root = tmp_path / "lookup"
    result = collect_one(pg_dsn, root, body(ada="ADA-1"), ada="ADA-1")
    run = UUID(result.run_id)
    with pytest.raises(ReplayError, match="replay_source"):
        prepare_replay(pg_dsn, run, root, "kimdis-normalized-v1")
    request = replace(
        legacy,
        diavgeia_run_ids=(run,),
        archive_bindings=tuple(
            replace(binding, run_id=run, root=root) if binding.source == "diavgeia" else binding
            for binding in legacy.archive_bindings
        ),
        observation_cutoff=datetime.now(UTC),
    )
    request = replace(
        request, archive_bindings=tuple(sorted(request.archive_bindings, key=lambda b: b.run_id))
    )
    before = state(pg_dsn)
    with reader(pg_dsn) as (dsn, _):
        old_body, _ = prepare_citation_readout(dsn, legacy)
        old_report = subject(tmp_path / "old", old_body)
        old = prepare_citation_acceptance(dsn, legacy, old_report)
        new_body, citations = prepare_citation_readout(dsn, request)
        assert citations.outcome_counts["resolved"] == 1
        target = next(e for e in json.loads(new_body)["evidence"] if e["source"] == "diavgeia")
        assert target["json_pointer"] == ""
        assert target["field_locations"]["ada"]["json_pointer"] == "/ada"
        report = subject(tmp_path / "new", new_body)
        prepared = prepare_citation_acceptance(dsn, request, report)
        assert prepared.assessment.status == "ready"
        assert prepared.assessment.policy_version == "1.2.0"
        assert old.assessment.policy_version == "1.0.0"
        assert prepare_citation_acceptance(dsn, legacy, old_report).body == old.body
        monkeypatch.setenv("NIMA_DATABASE_URL", dsn)
        assert (
            main(
                replay_args(
                    run,
                    root,
                    tmp_path / "replay",
                    "diavgeia-commitment-v1",
                    "--source",
                    "diavgeia-commitment-lookup",
                )
            )
            == 0
        )
        assert json.loads(capsys.readouterr().out)["normalized_count"] == 1
        assert state(pg_dsn) == before
        path = request_file(tmp_path, request)
        with journal_role(pg_dsn) as writer:
            attempt = uuid4()
            recorded = record_citation_acceptance(dsn, writer, attempt, path, report)
            assert recorded["execution_state"] == "assessed"
            outcome = recorded["outcome"]
            assert isinstance(outcome, dict) and outcome["data_fitness"] == "ready"
            report.unlink()
            assert record_citation_acceptance(dsn, writer, attempt, path, report)["reused"]


def test_search_and_lookup_share_version_identity_but_retain_each_raw_pointer(
    pg_dsn: str,
    tmp_path: Path,
) -> None:
    migrate(pg_dsn)
    adapter = CommitmentAdapter(CommitmentQuery("99999", "2026-01-01", "2026-01-02"))
    raw = search_page(0, 1, 100, [decision(ADA, decisionTypeId="Β.1.3")])
    with httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, content=raw))
    ) as client:
        search = collect(
            None,
            Limits(max_pages=1, max_attempts=1),
            Archive(tmp_path / "search"),
            client=client,
            database_dsn=pg_dsn,
            adapter=adapter,
            clock=Clock(),
        )
    lookup = collect_one(pg_dsn, tmp_path / "lookup", body())
    with psycopg.connect(pg_dsn) as connection:
        assert connection.execute("SELECT count(*) FROM nima.record_versions").fetchone() == (1,)
        assert connection.execute("SELECT count(*) FROM nima.observations").fetchone() == (2,)
    for result, root, pointer in [
        (search, tmp_path / "search", "/decisions/0"),
        (lookup, tmp_path / "lookup", ""),
    ]:
        source = (
            adapter
            if result is search
            else adapter_from_run(
                "diavgeia-commitment-lookup-v1", CommitmentLookupQuery(ADA).payload()
            )
        )
        report, counts = prepare_replay(
            pg_dsn, UUID(result.run_id), root, source.normalizer_version, source
        )
        assert counts.normalized_count == 1
        assert json.loads(report)["pages"][0]["records"][0]["json_pointer"] == pointer


def test_wrong_identity_is_archived_but_never_committed_as_the_requested_target(
    pg_dsn: str,
    tmp_path: Path,
) -> None:
    migrate(pg_dsn)
    result = collect_one(pg_dsn, tmp_path / "raw", body(ada="ΩΨΧΦΥ-ΤΣ2"))
    assert result.status == "failed" and result.pages == result.records == 0
    with psycopg.connect(pg_dsn) as connection:
        assert connection.execute("SELECT count(*) FROM nima.observations").fetchone() == (0,)
