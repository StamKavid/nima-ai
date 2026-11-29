"""Historical reports stay verifiable after active metadata changes, with fresh proof."""

import json
from dataclasses import replace
from pathlib import Path
from typing import Any, cast

import pytest

from nima.analytics import buyer_readout
from nima.analytics.buyer_request import read_buyer_request
from nima.contracts import acceptance
from nima.contracts.u3_profiles import legacy_profile
from nima.dataops.buyer_acceptance import prepare_buyer_acceptance
from nima.insights.buyer_participation import prepare_buyer_insight
from nima.semantics import buyer_concentration
from nima.views.buyer_evidence import prepare_buyer_evidence_view
from nima.views.html import render_view
from tests.test_analytics_snapshot import reader, state
from tests.test_buyer_view_native import selection


def test_historical_public_chain_keeps_exact_bytes_after_active_metadata_drift(
    pg_dsn: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entry = selection(pg_dsn, tmp_path / "capture")
    request = read_buyer_request(entry.request_path)
    before = state(pg_dsn)
    with reader(pg_dsn) as (dsn, _):
        sidecar = prepare_buyer_acceptance(dsn, request, entry.report_path)
        insight = prepare_buyer_insight(dsn, request, entry.report_path)
        view = render_view(prepare_buyer_evidence_view(dsn, (entry,)))
        active_metric = {**buyer_concentration.definition(), "status": "reviewed"}
        active_policy = {**acceptance.definition(), "version": "fixture-future"}
        monkeypatch.setattr(buyer_readout, "definition", lambda: active_metric)
        monkeypatch.setattr(buyer_readout, "reference_sql", lambda: "SELECT future_sql")
        monkeypatch.setattr(acceptance, "definition", lambda: active_policy)
        assert prepare_buyer_acceptance(dsn, request, entry.report_path) == sidecar
        assert prepare_buyer_insight(dsn, request, entry.report_path) == insight
        assert render_view(prepare_buyer_evidence_view(dsn, (entry,))) == view
        assert json.loads(insight.body)["answer"] is None
    assert state(pg_dsn) == before


def test_forged_profile_is_refused_before_cohort_access(monkeypatch: pytest.MonkeyPatch) -> None:
    from nima.analytics.result import ReadoutError

    def forbidden(*args: Any) -> Any:
        pytest.fail("Unregistered profile reached SQL")

    monkeypatch.setattr(buyer_readout, "read_cohort", forbidden)
    forged = replace(legacy_profile(), sql="SELECT unregistered")
    with pytest.raises(ReadoutError, match="^analytics_metric$"):
        buyer_readout.prepare_buyer_result("PRIVATE_DSN", cast(Any, None), forged)


def test_hypothetical_certificate_cannot_enter_public_insight_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from nima.insights import buyer_participation as insights
    from tests.buyer_insight_samples import certified, frame
    from tests.test_citation_acceptance import subject

    request, parent, fresh = frame(tmp_path, monkeypatch)
    parent, future = certified(parent, fresh)
    report = subject(tmp_path / "future", parent)
    monkeypatch.setattr(insights, "prepare_buyer_acceptance", lambda *_: future)
    with pytest.raises(insights.InsightError, match="^insight_contract$"):
        insights.prepare_buyer_insight("fixture", request, report)


def test_unknown_connector_in_fresh_cohort_cannot_publish_a_legacy_assessment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from nima.analytics.metric_readout import cohort_hash
    from nima.dataops import buyer_acceptance
    from nima.identity.artifacts import encode
    from tests.buyer_acceptance_samples import observation, producer
    from tests.test_citation_acceptance import subject

    request, fresh = producer((observation(),))
    cohort = json.loads(fresh.cohort_json)
    cohort["runs"][0]["connector_version"] = "future-connector"
    parent = json.loads(fresh.body)
    parent["cohort_sha256"] = cohort_hash(cohort)
    fresh = replace(fresh, body=encode(parent), cohort_json=encode(cohort).decode())
    monkeypatch.setattr(buyer_acceptance, "prepare_buyer_result", lambda *_: fresh)
    with pytest.raises(buyer_acceptance.BuyerAcceptanceError, match="^acceptance_contract$"):
        prepare_buyer_acceptance("fixture", request, subject(tmp_path / "reports", fresh.body))


def test_fresh_metadata_difference_cannot_be_attached_to_the_saved_parent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from nima.dataops import buyer_acceptance
    from nima.identity.artifacts import encode
    from tests.buyer_acceptance_samples import observation, producer
    from tests.test_citation_acceptance import subject

    request, fresh = producer((observation(),))
    report = subject(tmp_path / "reports", fresh.body)
    changed = json.loads(fresh.body)
    changed["interpretation_limits"] = ["Different verified-producer metadata"]
    newer = replace(fresh, body=encode(changed))
    monkeypatch.setattr(buyer_acceptance, "prepare_buyer_result", lambda *_: newer)
    with pytest.raises(buyer_acceptance.BuyerAcceptanceError, match="^acceptance_evidence$"):
        prepare_buyer_acceptance("fixture", request, report)


def test_public_insight_keeps_size_limit_before_new_profile_decoding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from nima.dataops.buyer_acceptance import MAX_ACCEPTANCE_BYTES
    from nima.insights import buyer_participation as insights
    from tests.buyer_insight_samples import frame
    from tests.test_citation_acceptance import subject

    request, parent, fresh = frame(tmp_path, monkeypatch)
    oversized = replace(fresh, body=b" " * (MAX_ACCEPTANCE_BYTES + 1))
    monkeypatch.setattr(insights, "prepare_buyer_acceptance", lambda *_: oversized)
    with pytest.raises(insights.InsightError, match="^insight_limit$"):
        insights.prepare_buyer_insight("fixture", request, subject(tmp_path / "parent", parent))
