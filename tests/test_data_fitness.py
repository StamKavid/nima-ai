"""The shared path from a report to a sealed sidecar refuses anything it cannot verify."""

from typing import Any

import pytest

from nima.contracts import acceptance as policy
from nima.dataops import data_fitness as fitness
from nima.dataops.acceptance_files import AcceptanceError


class UseError(AcceptanceError):
    pass


def test_refusals_take_the_calling_uses_class_and_keep_the_code() -> None:
    with (
        pytest.raises(UseError, match="^acceptance_evidence$") as caught,
        fitness.raising(UseError),
    ):
        raise AcceptanceError("acceptance_evidence")
    assert caught.value.__cause__ is None and caught.value.__suppress_context__


def test_unexpected_errors_are_not_disguised_as_refusals() -> None:
    with pytest.raises(LookupError), fitness.raising(UseError):
        raise LookupError("a programming error stays visible")


@pytest.mark.parametrize("value", [None, "text", {}, [""], ["ok", 1]])
def test_text_lists_are_strict(value: Any) -> None:
    with pytest.raises(AcceptanceError, match="^acceptance_contract$"):
        fitness.texts(value)


def test_changed_policy_content_is_refused_even_with_the_same_version() -> None:
    metadata = policy.definition()
    assert fitness.pinned_policy(metadata).metadata == metadata
    metadata["amount_eligibility"] = "eligible"
    with pytest.raises(AcceptanceError, match="^acceptance_contract$"):
        fitness.pinned_policy(metadata)


def test_every_policy_check_has_a_place_in_the_sidecar_order() -> None:
    reasons = policy.definition()["failure_reasons"]
    assert isinstance(reasons, dict)
    assert len(set(fitness.CHECKS)) == len(fitness.CHECKS)
    assert set(fitness.CHECKS) == set(reasons)
