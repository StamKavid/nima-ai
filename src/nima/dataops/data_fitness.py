"""One path from a private report to a sealed fitness sidecar, shared by every use.

A use module states its own facts and wording. This module owns the order of the proof:
validate the command, rebuild the report, compare exact bytes, check the policy result and
seal the sidecar. It holds no use-specific rule and never requests a source.
"""

import hashlib
import json
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Protocol, Self, cast

import psycopg

from nima.analytics.request import RequestError, constant_hook, pairs_hook
from nima.analytics.result import ReadoutError
from nima.contracts import acceptance as policy
from nima.contracts.acceptance_history import POLICY_SHA256
from nima.contracts.history import valid_digest
from nima.contracts.u3_profiles import U3Profile
from nima.dataops.acceptance_files import AcceptanceError, read_subject, valid_path
from nima.identity import AssessmentError
from nima.identity.artifacts import encode

MAX_ACCEPTANCE_BYTES = 64 * 1024
# Sidecars list checks in this order, so changing it changes published bytes.
CHECKS = (
    "bindings",
    "evidence",
    "keys",
    "membership",
    "page_accounting",
    "capture_completeness",
    "selection",
    "eligibility",
    "comparability",
)
_REASONS = {
    "analytics_input": "acceptance_input",
    "analytics_limit": "acceptance_limit",
    "analytics_archive": "acceptance_evidence",
    "analytics_coverage": "acceptance_evidence",
    "analytics_projection": "acceptance_evidence",
    "analytics_evidence": "acceptance_evidence",
    "analytics_role": "acceptance_database",
    "analytics_schema": "acceptance_database",
    "analytics_database": "acceptance_database",
    "analytics_version": "acceptance_contract",
    "analytics_metric": "acceptance_contract",
    "analytics_contract": "acceptance_contract",
    "analytics_output": "acceptance_output",
    "citation_input": "acceptance_input",
    "citation_limit": "acceptance_limit",
    "citation_evidence": "acceptance_evidence",
    "citation_database": "acceptance_database",
    "citation_contract": "acceptance_contract",
    "citation_output": "acceptance_output",
}


@dataclass(frozen=True)
class PreparedAcceptance:
    body: bytes = field(repr=False)
    assessment: policy.Assessment
    subject_sha256: str


@dataclass(frozen=True)
class AcceptanceExport:
    artifact_sha256: str
    subject_sha256: str
    decision: str
    policy_sha256: str

    @classmethod
    def of(cls, artifact_sha256: str, prepared: PreparedAcceptance) -> Self:
        assessment = prepared.assessment
        return cls(
            artifact_sha256, prepared.subject_sha256, assessment.status, assessment.policy_sha256
        )


@dataclass(frozen=True)
class PinnedPolicy:
    metadata: dict[str, object]
    sha256: str


@dataclass(frozen=True)
class Statement:
    """What one use says about its report; nothing is accepted until `seal` returns."""

    version: str
    rules: PinnedPolicy
    facts: policy.DatasetFacts
    subject: dict[str, object]
    interpretation_limits: list[str]
    profile: U3Profile | None = None
    extra_limitations: frozenset[str] = frozenset()


class Rebuilt(Protocol):
    @property
    def body(self) -> bytes: ...


def refuse() -> AcceptanceError:
    return AcceptanceError("acceptance_contract")


@contextmanager
def raising(error: type[AcceptanceError]) -> Iterator[None]:
    """Give every refusal the calling use's exception class, with the same fixed code."""
    try:
        yield
    except AcceptanceError as refusal:
        raise error(str(refusal)) from None


def fields(value: object, names: str) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != set(names.split()):
        raise refuse()
    return cast(dict[str, object], value)


def load(body: bytes | str) -> object:
    return json.loads(body, object_pairs_hook=pairs_hook, parse_constant=constant_hook)


def number(value: object) -> int:
    if type(value) is not int or value < 0:
        raise refuse()
    return value


def text(value: object) -> str:
    if not isinstance(value, str) or not value:
        raise refuse()
    return value


def texts(value: object) -> None:
    if not isinstance(value, list):
        raise refuse()
    for item in value:
        text(item)


def rows(value: object) -> list[dict[str, object]]:
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise refuse()
    return cast(list[dict[str, object]], value)


def check_command(dsn: object, report: Path) -> None:
    if (
        not isinstance(dsn, str)
        or not dsn.strip()
        or not valid_path(report)
        or report.suffix != ".json"
        or not valid_digest(report.stem)
    ):
        raise AcceptanceError("acceptance_input")


def requested[T](read: Callable[[], T]) -> T:
    try:
        return read()
    except RequestError as error:
        raise AcceptanceError(_REASONS.get(error.reason, "acceptance_input")) from None


def read_request_file[T](
    request_file: Path, output_directory: Path, read: Callable[[Path], T]
) -> T:
    if not valid_path(request_file) or not valid_path(output_directory):
        raise AcceptanceError("acceptance_input")
    return requested(lambda: read(request_file))


def reconstruct[T: Rebuilt](
    report: Path, limit: int, rebuild: Callable[[bytes], T], expected: type[T]
) -> T:
    """Rebuild once from evidence and require the same bytes as the private report."""
    original = read_subject(report, limit=limit)
    try:
        fresh = rebuild(original)
    except ReadoutError as error:
        raise AcceptanceError(_REASONS.get(error.reason, "acceptance_contract")) from None
    except psycopg.Error:
        raise AcceptanceError("acceptance_database") from None
    if not isinstance(fresh, expected) or not isinstance(fresh.body, bytes):
        raise refuse()
    if len(fresh.body) > limit:
        raise AcceptanceError("acceptance_limit")
    if original != fresh.body:
        raise AcceptanceError("acceptance_evidence")
    return fresh


def pinned_policy(
    metadata: dict[str, object] | None = None, sha256: str = POLICY_SHA256
) -> PinnedPolicy:
    """The installed policy, refused if its content no longer matches the recorded hash."""
    metadata = policy.definition() if metadata is None else metadata
    if hashlib.sha256(encode(metadata)).hexdigest() != sha256:
        raise refuse()
    return PinnedPolicy(metadata, sha256)


def identity(
    name: str, definition: dict[str, object], facts: policy.DatasetFacts
) -> dict[str, object]:
    return {
        "id": definition[name],
        "status": definition["status"],
        "definition_sha256": facts.binding.definition_sha256,
        "sql_sha256": facts.binding.sql_sha256,
    }


def seal(state: Callable[[], Statement], *, limit: int) -> tuple[bytes, policy.Assessment]:
    """Evaluate one statement and encode its sidecar; anything unexpected is refused."""
    try:
        statement = state()
        facts = statement.facts
        assessment = (
            policy.evaluate(facts)
            if statement.profile is None
            else policy.evaluate(facts, statement.profile)
        )
        _check_assessment(assessment, statement)
        output = {
            "version": statement.version,
            "subject": statement.subject,
            "policy": {
                "definition": statement.rules.metadata,
                "definition_sha256": statement.rules.sha256,
            },
            "assessment": asdict(assessment),
            "interpretation_limits": statement.interpretation_limits,
        }
        return encode(output, limit=limit), assessment
    except AcceptanceError:
        raise
    except AssessmentError:
        raise AcceptanceError("acceptance_limit") from None
    except (ValueError, TypeError, KeyError, AttributeError, IndexError, RecursionError):
        raise refuse() from None


def _check_assessment(assessment: policy.Assessment, statement: Statement) -> None:
    metadata, facts = statement.rules.metadata, statement.facts
    binding = facts.binding
    if (
        not isinstance(assessment, policy.Assessment)
        or assessment.policy_sha256 != statement.rules.sha256
        or assessment.policy_id != metadata["id"]
        or assessment.policy_version != metadata["version"]
        or assessment.use != binding.use
        or assessment.request_sha256 != binding.request_sha256
        or assessment.cohort_sha256 != binding.cohort_sha256
        or assessment.definition_sha256 != binding.definition_sha256
        or assessment.sql_sha256 != binding.sql_sha256
        or assessment.provider_status != facts.provider_status
        or not valid_digest(assessment.facts_sha256)
        or assessment.status not in {"ready", "limited", "blocked", "not_assessed"}
        or assessment.amount_eligibility != "not_applicable"
        or assessment.counts != tuple(sorted(facts.counts, key=lambda c: c.name))
        or assessment.required_checks
        != tuple(cast(dict[str, list[str]], metadata["required_checks"])[binding.use])
        or tuple(c.check_id for c in assessment.checks) != CHECKS
    ):
        raise refuse()
    failures = cast(dict[str, tuple[str, ...]], metadata["failure_reasons"])
    for check in assessment.checks:
        reasons = {
            "passed": (metadata["successful_check_reason"],),
            "failed": failures[check.check_id],
            "not_assessed": cast(tuple[str, ...], metadata["unassessed_reasons"]),
            "not_applicable": (metadata["not_applicable_reason"],),
        }
        if check.status not in reasons or check.reason not in reasons[check.status]:
            raise refuse()
    allowed = set(cast(dict[str, tuple[str, ...]], metadata["limiting_counts"])[binding.use])
    if (
        not isinstance(assessment.limitations, tuple)
        or set(assessment.limitations) - allowed - statement.extra_limitations
        or assessment.limitations != tuple(sorted(set(assessment.limitations)))
        or (assessment.status != "limited" and assessment.limitations)
    ):
        raise refuse()


def published(publish: Callable[[], str]) -> str:
    try:
        return publish()
    except (OSError, AssessmentError):
        raise AcceptanceError("acceptance_output") from None
