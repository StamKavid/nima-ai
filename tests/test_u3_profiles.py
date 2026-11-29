"""Closed historical metadata: no caller-built certificate or current-default drift."""

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from nima.contracts import acceptance
from nima.contracts.u3_profiles import (
    U3ProfileError,
    legacy_profile,
    require_assessment,
    require_profile,
    resolve_profile,
)
from nima.semantics import buyer_concentration


def parent() -> dict[str, object]:
    profile = legacy_profile()
    return {
        "version": profile.report_version,
        "source": profile.source,
        "metric": {"definition": profile.metric(), "definition_sha256": profile.metric_sha256},
        "evidence": [{"normalizer_version": profile.source_profile[2]}],
    }


def test_snapshot_pins_current_legacy_metadata_and_returns_independent_copies() -> None:
    profile = legacy_profile()
    assert profile.metric() == {**buyer_concentration.definition(), "status": "draft"}
    assert (
        profile.metric_sha256 == "756f73916ccc0bcb03e2975d5c7419e137fb9004fda72a9ed0eba717c0530e11"
    )
    assert profile.policy_sha256 == acceptance.definition_sha256()
    assert profile.sql == buyer_concentration.reference_sql()
    assert profile.sql_sha256 == profile.metric()["sql_sha256"]
    assert json.dumps(profile.policy(), sort_keys=True) == json.dumps(
        acceptance.definition(), sort_keys=True
    )
    assert require_profile(profile) == resolve_profile(parent())
    copy = profile.metric()
    copy["status"] = "certified"
    assert legacy_profile().metric()["status"] == "draft"
    assert len({profile}) == 1


@pytest.mark.parametrize(
    "field,value",
    [
        ("source", "other"),
        ("metric_json", "{}"),
        ("policy_json", "{}"),
        ("sql", "SELECT 1"),
        ("source_profile", ("kimdis", "future", "future")),
    ],
)
def test_caller_created_profile_must_match_every_compiled_field(field: str, value: Any) -> None:
    with pytest.raises(U3ProfileError, match="^u3_profile_contract$"):
        require_profile(replace(legacy_profile(), **{field: value}))


@pytest.mark.parametrize("status", ["reviewed", "certified"])
def test_review_status_is_not_an_admission_override(status: str) -> None:
    value = parent()
    metric = value["metric"]
    assert isinstance(metric, dict)
    metric["definition"]["status"] = status
    with pytest.raises(U3ProfileError):
        resolve_profile(value)


@pytest.mark.parametrize(
    "field,value",
    [
        ("version", "future"),
        ("source", "other"),
        ("metric", None),
        ("evidence", [{"normalizer_version": "future"}]),
        ("evidence", None),
    ],
)
def test_unknown_report_bindings_fail_closed(field: str, value: object) -> None:
    report = parent()
    report[field] = value
    with pytest.raises(U3ProfileError):
        resolve_profile(report)


def test_unknown_digest_and_non_object_fail_closed() -> None:
    report = parent()
    metric = report["metric"]
    assert isinstance(metric, dict)
    metric["definition_sha256"] = "f" * 64
    for value in (report, None, {}, {"version": float("nan")}):
        with pytest.raises(U3ProfileError):
            resolve_profile(value)


def test_active_metadata_change_cannot_rewrite_the_snapshot(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    before = legacy_profile()
    monkeypatch.setattr(buyer_concentration, "definition", lambda: {"status": "certified"})
    monkeypatch.setattr(acceptance, "definition", lambda: {"version": "future"})
    assert legacy_profile() == before
    assert resolve_profile(parent()) == before


@pytest.mark.parametrize("fault", ["snapshot", "sql", "missing"])
def test_packaged_resources_are_hash_checked_before_use(
    fault: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from importlib.resources import files

    from nima.contracts import u3_profiles

    for name in ("u3-legacy-v1.json", "u3-legacy-v1.sql"):
        (tmp_path / name).write_bytes(files("nima.contracts").joinpath(name).read_bytes())
    name = "u3-legacy-v1.sql" if fault == "sql" else "u3-legacy-v1.json"
    if fault == "missing":
        (tmp_path / name).unlink()
    else:
        (tmp_path / name).write_bytes((tmp_path / name).read_bytes() + b"tampered")
    monkeypatch.setattr(u3_profiles, "files", lambda _: tmp_path)
    with pytest.raises(U3ProfileError):
        legacy_profile()


def sidecar() -> dict[str, Any]:
    profile = legacy_profile()
    return {
        "version": "nima-buyer-acceptance-v1",
        "subject": {
            "version": profile.report_version,
            "metric": {
                "id": profile.metric()["metric"],
                "status": "draft",
                "definition_sha256": profile.metric_sha256,
                "sql_sha256": profile.sql_sha256,
            },
            "run_profiles": [
                {
                    "source": "kimdis",
                    "connector_version": "kimdis-contract-v1",
                    "normalizer_version": "kimdis-normalized-v1",
                }
            ],
        },
        "policy": {"definition": profile.policy(), "definition_sha256": profile.policy_sha256},
        "assessment": {
            "use": "U3",
            "policy_id": profile.policy()["id"],
            "policy_version": "1.0.0",
            "policy_sha256": profile.policy_sha256,
            "definition_sha256": profile.metric_sha256,
            "sql_sha256": profile.sql_sha256,
        },
    }


def test_registered_assessment_pair_is_accepted() -> None:
    require_assessment(legacy_profile(), sidecar())


@pytest.mark.parametrize(
    "path",
    [
        "version",
        "subject.version",
        "subject.metric.status",
        "policy.definition",
        "policy.definition_sha256",
        "assessment.policy_id",
        "assessment.policy_version",
        "assessment.policy_sha256",
        "assessment.definition_sha256",
        "assessment.sql_sha256",
        "assessment.use",
    ],
)
def test_crossed_or_forged_assessment_pair_is_rejected(path: str) -> None:
    value = sidecar()
    row = value
    keys = path.split(".")
    for key in keys[:-1]:
        row = row[key]
    row[keys[-1]] = "future"
    with pytest.raises(U3ProfileError):
        require_assessment(legacy_profile(), value)


def test_assessment_unknown_run_profile_and_non_object_are_refused() -> None:
    value = sidecar()
    value["subject"]["run_profiles"][0]["connector_version"] = "future"
    for candidate in (value, None, {}):
        with pytest.raises(U3ProfileError):
            require_assessment(legacy_profile(), candidate)


def test_explicit_legacy_policy_matches_default_and_ignores_active_metadata(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from tests.test_dataset_acceptance import facts

    data = facts("U3")
    before = acceptance.evaluate(data)
    assert acceptance.evaluate(data, legacy_profile()) == before
    monkeypatch.setattr(acceptance, "definition", lambda: {"version": "future"})
    assert acceptance.evaluate(data, legacy_profile()) == before


@pytest.mark.parametrize("use", ["U1", "U2", "U4", "citations"])
def test_legacy_u3_profile_cannot_be_applied_to_another_use(use: str) -> None:
    from tests.test_dataset_acceptance import facts

    data = facts(use)
    before = acceptance.evaluate(data)
    with pytest.raises(acceptance.AcceptanceError, match="^acceptance_input$"):
        acceptance.evaluate(data, legacy_profile())
    assert acceptance.evaluate(data) == before
