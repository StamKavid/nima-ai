"""The closed error vocabulary and report envelope shared by the analytics exporters."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Never
from uuid import UUID

import pytest

from nima.analytics import (
    buyer_readout,
    change_readout,
    citation_readout,
    cpv_readout,
    export,
    metric_readout,
)
from nima.analytics.metric_readout import cohort_hash, definition_hash, exporting, report, verifying
from nima.analytics.reconcile import ReconciliationError, VerifiedPage
from nima.analytics.request import RequestError
from nima.analytics.result import ReadoutError
from nima.analytics.snapshot import SnapshotError
from nima.graph.pilot_archive import PilotArchiveError
from nima.publication import PublicationError
from nima.semantics import cpv_period, participation
from nima.sources.metadata_extract import MetadataError

RUN = UUID(int=1)


@pytest.mark.parametrize(
    ("error", "reason"),
    [
        (ReadoutError("analytics_metric"), "analytics_metric"),
        (SnapshotError("analytics_role"), "analytics_role"),
        (ReconciliationError("analytics_evidence"), "analytics_evidence"),
        (RequestError("analytics_input"), "analytics_input"),
        (PilotArchiveError("private"), "analytics_archive"),
        (participation.SemanticError("private"), "analytics_input"),
        (MetadataError("private"), "analytics_evidence"),
        (KeyError("private"), "analytics_evidence"),
        (TypeError("private"), "analytics_evidence"),
        (ValueError("private"), "analytics_evidence"),
        (IndexError("private"), "analytics_evidence"),
        (OSError("private"), "analytics_output"),
    ],
)
def test_verification_failures_close_to_one_reason(error: Exception, reason: str) -> None:
    with pytest.raises(ReadoutError) as caught, verifying():
        raise error
    assert caught.value.reason == str(caught.value) == reason
    assert caught.value.__cause__ is None


def test_an_unlisted_failure_is_not_disguised_as_a_refusal() -> None:
    with pytest.raises(RuntimeError, match="^defect$"), verifying():
        raise RuntimeError("defect")
    with pytest.raises(ValueError, match="^defect$"), exporting():
        raise ValueError("defect")


@pytest.mark.parametrize(
    ("module", "prepare", "error"),
    [
        (
            buyer_readout,
            buyer_readout.prepare_buyer_result,
            participation.SemanticError("private"),
        ),
        (cpv_readout, cpv_readout.prepare_cpv_result, cpv_period.SemanticError("private")),
        (
            change_readout,
            change_readout.prepare_change_result,
            participation.SemanticError("private"),
        ),
    ],
)
def test_each_metric_reports_its_own_refused_input(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    prepare: Callable[..., object],
    error: Exception,
) -> None:
    def fail(*args: object, **kwargs: object) -> Never:
        raise error

    class Request:
        run_ids = (RUN,)

    # The first read of each path; raising there reaches the handler without a database.
    monkeypatch.setattr(module, "connected" if module is change_readout else "read_cohort", fail)
    with pytest.raises(ReadoutError) as caught:
        prepare("unused", Request())
    assert caught.value.reason == "analytics_input"


@pytest.mark.parametrize(
    ("module", "reader", "exporter", "vocabulary"),
    [
        (export, "read_request", export.export_readout, "analytics"),
        (buyer_readout, "read_buyer_request", buyer_readout.export_buyer_readout, "analytics"),
        (cpv_readout, "read_cpv_request", cpv_readout.export_cpv_readout, "analytics"),
        (change_readout, "read_change_request", change_readout.export_change_readout, "analytics"),
        (
            citation_readout,
            "read_citation_request",
            citation_readout.export_citation_readout,
            "citation",
        ),
    ],
)
def test_every_exporter_closes_publication_failures_in_its_own_vocabulary(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    reader: str,
    exporter: Callable[[str, Path, Path], object],
    vocabulary: str,
) -> None:
    for error, reason in (
        (RequestError("fixed_reason"), "fixed_reason"),
        (PublicationError("assessment_limit"), f"{vocabulary}_limit"),
        (PublicationError("output_io"), f"{vocabulary}_output"),
        (OSError("private"), f"{vocabulary}_output"),
    ):

        def fail(path: Path, error: Exception = error) -> Never:
            raise error

        monkeypatch.setattr(module, reader, fail)
        with pytest.raises(ReadoutError) as caught:
            exporter("unused", Path("/request.json"), Path("/output"))
        assert caught.value.reason == reason


class _Result:
    def payload(self) -> object:
        return {"records": 1}


class _Request:
    request_sha256 = "c" * 64

    def semantic_payload(self) -> dict[str, object]:
        return {"buyer": "B1"}


def _report(document: dict[str, object] | None, pages: tuple[VerifiedPage, ...]) -> bytes:
    return report(
        "nima-example-v1",
        {"id": "example"},
        _Result(),
        _Request(),
        document,
        pages,
        quality={"source_current": "not_established"},
        interpretation_limits=["A limit."],
        evidence=[{"observation_id": 1}],
        run_facts={"earlier": []},
    )


def test_the_report_envelope_is_complete_and_never_invents_a_cohort() -> None:
    document: dict[str, object] = {"records": []}
    assert json.loads(_report(document, ())) == {
        "version": "nima-example-v1",
        "source": "kimdis.contract",
        "metric": {
            "definition": {"id": "example"},
            "definition_sha256": definition_hash({"id": "example"}),
            "result": {"records": 1},
        },
        "request": {"buyer": "B1"},
        "request_sha256": "c" * 64,
        "cohort_sha256": cohort_hash(document),
        "quality": {"source_current": "not_established"},
        "interpretation_limits": ["A limit."],
        "verified_pages": [],
        "evidence": [{"observation_id": 1}],
        "run_facts": {"earlier": []},
    }
    assert json.loads(_report(None, ()))["cohort_sha256"] is None


def test_the_report_envelope_refuses_an_oversized_report(monkeypatch: pytest.MonkeyPatch) -> None:
    size = len(_report({}, ()))
    monkeypatch.setattr(metric_readout, "MAX_RESULT_BYTES", size - 1)
    with pytest.raises(ReadoutError, match="^analytics_limit$"):
        _report({}, ())
