"""Closed draft/reviewed U3 snapshots; certification is not registered."""

import hashlib
import json
from dataclasses import dataclass
from importlib.resources import files
from typing import Any, cast

SNAPSHOT_SHA256 = "67111fc562268a059a9ec50d49749e2608c668ace2eb66ff0dcc783df8d7e592"
METRIC_SHA256 = "756f73916ccc0bcb03e2975d5c7419e137fb9004fda72a9ed0eba717c0530e11"
POLICY_SHA256 = "f0a50c1b405ed1a581022641f69d7fd272da85e2d5ab6c69ac4e83c46ef9ef06"
SQL_SHA256 = "dcc0586db13667925d2d080fbaa4bb7a9defa1282009697ccb38c9938272118c"
REVIEWED_SNAPSHOT_SHA256 = "53fa4d9839e4d26554f0826acfb13ad5951b463ce76548cf9086cfdac4228ec1"
REVIEWED_METRIC_SHA256 = "da13c9991c0f981f376633697fcb43959d5c593677fdc23ca83e832c6ae6011a"
REVIEWED_POLICY_SHA256 = "7dfb2f22bf63f2d6f6c369f4c87393ad485f6c7ec903d86b6bf8939c5ed3e6f4"


class U3ProfileError(ValueError):
    def __init__(self) -> None:
        super().__init__("u3_profile_contract")


def _json(value: object) -> str:
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    )


def _sha(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


@dataclass(frozen=True)
class U3Profile:
    report_version: str
    source: str
    source_profile: tuple[str, str, str]
    metric_json: str
    policy_json: str
    sql: str

    def metric(self) -> dict[str, Any]:
        return cast(dict[str, Any], json.loads(self.metric_json))

    def policy(self) -> dict[str, Any]:
        return cast(dict[str, Any], json.loads(self.policy_json))

    @property
    def metric_sha256(self) -> str:
        return _sha(self.metric_json)

    @property
    def policy_sha256(self) -> str:
        return _sha(self.policy_json)

    @property
    def sql_sha256(self) -> str:
        return _sha(self.sql)


def _load_profile(
    name: str, snapshot_sha256: str, metric_sha256: str, policy_sha256: str
) -> U3Profile:
    """Verify packaged bytes before decoding; return immutable strings/fresh copies."""
    try:
        root = files("nima.contracts")
        raw = root.joinpath(name).read_bytes()
        sql = root.joinpath("u3-legacy-v1.sql").read_bytes()
        if hashlib.sha256(raw).hexdigest() != snapshot_sha256:
            raise U3ProfileError
        value = json.loads(raw)
        profile = U3Profile(
            value["report_version"],
            value["source"],
            tuple(value["source_profile"]),
            _json(value["metric"]),
            _json(value["policy"]),
            sql.decode("utf-8"),
        )
        if (profile.metric_sha256, profile.policy_sha256, profile.sql_sha256) != (
            metric_sha256,
            policy_sha256,
            SQL_SHA256,
        ):
            raise U3ProfileError
        return profile
    except (OSError, ValueError, TypeError, KeyError, UnicodeError, RecursionError):
        raise U3ProfileError from None


def legacy_profile() -> U3Profile:
    return _load_profile("u3-legacy-v1.json", SNAPSHOT_SHA256, METRIC_SHA256, POLICY_SHA256)


def reviewed_profile() -> U3Profile:
    """Owner-reviewed rules only; no real-data certification is registered."""
    return _load_profile(
        "u3-reviewed-v1.json",
        REVIEWED_SNAPSHOT_SHA256,
        REVIEWED_METRIC_SHA256,
        REVIEWED_POLICY_SHA256,
    )


def _profile_for_hash(value: object) -> U3Profile:
    if value == METRIC_SHA256:
        return legacy_profile()
    if value == REVIEWED_METRIC_SHA256:
        return reviewed_profile()
    raise U3ProfileError


def require_profile(profile: U3Profile) -> U3Profile:
    try:
        if type(profile) is not U3Profile or profile != _profile_for_hash(profile.metric_sha256):
            raise U3ProfileError
        return profile
    except (ValueError, TypeError, AttributeError, UnicodeError, RecursionError):
        raise U3ProfileError from None


def resolve_profile(report: object) -> U3Profile:
    """Select only the compiled exact definition and source tuple; no status override."""
    try:
        if not isinstance(report, dict):
            raise U3ProfileError
        metric = report["metric"]
        profile = _profile_for_hash(metric["definition_sha256"])
        if (
            report["version"] != profile.report_version
            or report["source"] != profile.source
            or _json(metric["definition"]) != profile.metric_json
            or metric["definition_sha256"] != profile.metric_sha256
            or not isinstance(report["evidence"], list)
            or any(e["normalizer_version"] != profile.source_profile[2] for e in report["evidence"])
        ):
            raise U3ProfileError
        return profile
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
        raise U3ProfileError from None


def require_assessment(profile: U3Profile, sidecar: object) -> None:
    """Require the registered metric/policy/source pair; subject bytes bind upstream."""
    try:
        require_profile(profile)
        if not isinstance(sidecar, dict):
            raise U3ProfileError
        metric, policy = profile.metric(), profile.policy()
        expected_metric = {
            "id": metric["metric"],
            "status": metric["status"],
            "definition_sha256": profile.metric_sha256,
            "sql_sha256": profile.sql_sha256,
        }
        assessment = sidecar["assessment"]
        expected = {
            "use": "U3",
            "policy_id": policy["id"],
            "policy_version": policy["version"],
            "policy_sha256": profile.policy_sha256,
            "definition_sha256": profile.metric_sha256,
            "sql_sha256": profile.sql_sha256,
        }
        if (
            sidecar["version"] != "nima-buyer-acceptance-v1"
            or sidecar["subject"]["version"] != profile.report_version
            or sidecar["subject"]["metric"] != expected_metric
            or _json(sidecar["policy"]["definition"]) != profile.policy_json
            or sidecar["policy"]["definition_sha256"] != profile.policy_sha256
            or any(assessment[k] != v for k, v in expected.items())
            or any(
                (r["source"], r["connector_version"], r["normalizer_version"])
                != profile.source_profile
                for r in sidecar["subject"]["run_profiles"]
            )
        ):
            raise U3ProfileError
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
        raise U3ProfileError from None
