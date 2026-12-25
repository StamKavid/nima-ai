"""The private publisher is a leaf that every report-writing package can use."""

from pathlib import Path

import pytest

from nima.identity import AssessmentError
from nima.publication import PublicationError, encode, publish
from scripts.dependency_graph import DEFAULT_SRC, build_graph

GRAPH = build_graph(DEFAULT_SRC)


def test_the_publisher_depends_on_no_other_nima_module() -> None:
    assert GRAPH["nima.publication"] == frozenset()


def test_only_the_graph_and_the_command_line_depend_on_identity() -> None:
    importers = {
        name
        for name, imported in GRAPH.items()
        if not name.startswith("nima.identity")
        and any(target.startswith("nima.identity") for target in imported)
    }
    assert importers == {
        "nima.__main__",
        "nima.graph.build",
        "nima.graph.commands",
        "nima.graph.export",
        "nima.graph.snapshot",
    }


def test_handling_a_publication_error_also_handles_a_cohort_refusal() -> None:
    with pytest.raises(PublicationError) as caught:
        raise AssessmentError("run_unavailable")
    assert caught.value.reason == str(caught.value) == "run_unavailable"


def test_the_publisher_raises_its_own_error(tmp_path: Path) -> None:
    with pytest.raises(PublicationError, match="^assessment_limit$") as limit:
        encode({"value": "long"}, limit=1)
    tmp_path.chmod(0o755)
    with pytest.raises(PublicationError, match="^output_path$") as path:
        publish(tmp_path, b"{}")
    assert type(limit.value) is type(path.value) is PublicationError
