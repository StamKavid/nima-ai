"""Owner-reviewed rules are a supported pair, never a real-data certificate."""

import json
from pathlib import Path
from typing import Any

import pytest

from nima.contracts import acceptance
from nima.contracts.u3_profiles import (
    U3Profile,
    U3ProfileError,
    legacy_profile,
    require_profile,
    resolve_profile,
    reviewed_profile,
)
from nima.semantics import buyer_concentration


def parent(profile: U3Profile) -> dict[str, Any]:
    return {
        "version": profile.report_version,
        "source": profile.source,
        "metric": {"definition": profile.metric(), "definition_sha256": profile.metric_sha256},
        "evidence": [{"normalizer_version": profile.source_profile[2]}],
    }


def test_reviewed_definition_changes_only_status_and_its_paired_policy_pin() -> None:
    old, new = legacy_profile(), reviewed_profile()
    assert new.metric()["status"] == "reviewed" and old.metric()["status"] == "draft"
    assert new.metric() == buyer_concentration.definition()
    assert new.metric_sha256 != old.metric_sha256 and new.policy_sha256 != old.policy_sha256
    assert new.sql == old.sql and new.sql_sha256 == old.sql_sha256
    assert {**old.metric(), "status": "reviewed"} == new.metric()
    policy = old.policy()
    policy["version"] = "1.1.0"
    policy["uses"]["U3"]["definition_sha256"] = new.metric_sha256
    assert policy == new.policy()
    assert json.dumps(acceptance.definition(), sort_keys=True) == json.dumps(
        old.policy(), sort_keys=True
    )
    for profile in (old, new):
        assert resolve_profile(parent(profile)) == require_profile(profile)


def test_new_reviewed_rules_do_not_admit_a_self_declared_certificate() -> None:
    value = parent(reviewed_profile())
    value["metric"]["definition"]["status"] = "certified"
    from nima.analytics.metric_readout import definition_hash

    value["metric"]["definition_sha256"] = definition_hash(value["metric"]["definition"])
    with pytest.raises(U3ProfileError):
        resolve_profile(value)


@pytest.mark.parametrize("damaged", ["legacy", "reviewed"])
def test_resource_damage_cannot_disable_the_other_profile(
    damaged: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from importlib.resources import files

    from nima.contracts import u3_profiles

    profiles = {"legacy": legacy_profile(), "reviewed": reviewed_profile()}
    for name in ("u3-legacy-v1.json", "u3-reviewed-v1.json", "u3-legacy-v1.sql"):
        (tmp_path / name).write_bytes(files("nima.contracts").joinpath(name).read_bytes())
    damaged_path = tmp_path / ("u3-" + damaged + "-v1.json")
    damaged_path.write_bytes(damaged_path.read_bytes() + b"\n")
    monkeypatch.setattr(u3_profiles, "files", lambda _: tmp_path)
    other = profiles["legacy" if damaged == "reviewed" else "reviewed"]
    assert require_profile(other) == resolve_profile(parent(other))
    with pytest.raises(U3ProfileError):
        resolve_profile(parent(profiles[damaged]))


def test_unknown_profile_hash_does_not_touch_packaged_resources(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from nima.contracts import u3_profiles

    value = parent(reviewed_profile())
    value["metric"]["definition_sha256"] = "f" * 64

    def forbidden(_: str) -> Any:
        pytest.fail("Unknown hash opened a profile resource")

    monkeypatch.setattr(u3_profiles, "files", forbidden)
    with pytest.raises(U3ProfileError):
        resolve_profile(value)
