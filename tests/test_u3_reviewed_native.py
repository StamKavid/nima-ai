"""Current reviewed metadata and old draft evidence coexist without certification."""

import json
from pathlib import Path

import pytest

from nima.analytics.buyer_readout import prepare_buyer_result
from nima.analytics.buyer_request import read_buyer_request
from nima.contracts.u3_profiles import (
    U3ProfileError,
    legacy_profile,
    require_assessment,
    reviewed_profile,
)
from nima.dataops.buyer_acceptance import prepare_buyer_acceptance
from nima.insights.buyer_participation import prepare_buyer_insight
from nima.views.buyer_evidence import prepare_buyer_evidence_view
from nima.views.html import render_view
from nima.views.request import BuyerViewEntry
from tests.test_analytics_snapshot import reader, state
from tests.test_buyer_view_native import selection
from tests.test_citation_acceptance import subject
from tests.test_graph_pilot_archive import state as archive_state


def test_both_profiles_keep_numeric_results_and_originals_but_refuse_certification(
    pg_dsn: str, tmp_path: Path
) -> None:
    current = selection(pg_dsn, tmp_path / "capture")
    request = read_buyer_request(current.request_path)
    before = state(pg_dsn), archive_state(tmp_path / "capture" / "raw")
    with reader(pg_dsn) as (dsn, _):
        old = prepare_buyer_result(dsn, request, legacy_profile())
        new = prepare_buyer_result(dsn, request)
        legacy = BuyerViewEntry("Legacy", current.request_path, subject(tmp_path / "old", old.body))
        assert old.metric == new.metric
        old_parent, new_parent = json.loads(old.body), json.loads(new.body)
        assert old_parent["evidence"] == new_parent["evidence"]
        assert old_parent["metric"]["result"] == new_parent["metric"]["result"]
        assert old_parent["metric"]["definition"]["status"] == "draft"
        assert new_parent["metric"]["definition"]["status"] == "reviewed"
        assessments = [
            prepare_buyer_acceptance(dsn, request, e.report_path) for e in (legacy, current)
        ]
        assert [a.assessment.policy_version for a in assessments] == ["1.0.0", "1.1.0"]
        assert assessments[0].assessment.counts == assessments[1].assessment.counts
        assert [a.assessment.status for a in assessments] == ["ready", "ready"]
        for profile, wrong in (
            (legacy_profile(), assessments[1]),
            (reviewed_profile(), assessments[0]),
        ):
            with pytest.raises(U3ProfileError):
                require_assessment(profile, json.loads(wrong.body))
        for entry in (legacy, current):
            insight = prepare_buyer_insight(dsn, request, entry.report_path)
            assert (
                insight.status == "review_required" and json.loads(insight.body)["answer"] is None
            )
        view = prepare_buyer_evidence_view(dsn, (legacy, current))
        html = render_view(view).decode()
        assert "Draft descriptive readout" in html and "Reviewed descriptive readout" in html
    assert (state(pg_dsn), archive_state(tmp_path / "capture" / "raw")) == before
