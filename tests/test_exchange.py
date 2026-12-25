"""One exchange carries every source request; these are the promises its callers rely on."""

import ast
import traceback
from pathlib import Path

import httpx
import pytest

from nima.ingestion.archive import Archive
from nima.ingestion.gemi import GemiLimits
from nima.ingestion.transport import USER_AGENT, CollectionStopped, Exchange, TransportFailed
from nima.sources.base import SourceRequest
from tests.test_collection import Clock
from tests.test_diavgeia_lookup import ADA, lookup, raw
from tests.test_gemi_collection import SOURCES, good, run

SOURCE = Path(__file__).resolve().parents[1] / "src" / "nima"
ASK = SourceRequest("GET", "https://source.example/item", {}, None, "application/json")
SECRET = "synthetic-secret"


@pytest.mark.parametrize("source", [*SOURCES, "ada"])
def test_direct_lookups_identify_themselves_like_every_other_source(
    source: str, tmp_path: Path
) -> None:
    seen: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers["user-agent"])
        content = raw() if source == "ada" else good(source)
        return httpx.Response(200, content=content, headers={"content-type": "application/json"})

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        if source == "ada":
            result = lookup((ADA,), tmp_path / "raw", client=client, clock=Clock())
        else:
            result = run(source, tmp_path / "raw", client, clock=Clock())
    assert result.status == "complete"
    assert seen == [USER_AGENT]


def test_only_the_exchange_sends_a_request() -> None:
    senders = {"stream", "send", "request", "get", "post", "build_request"}
    found = {
        (path.name, node.func.attr)
        for package in ("ingestion", "collection")
        for path in (SOURCE / package).glob("*.py")
        for node in ast.walk(ast.parse(path.read_text()))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in senders
        and ast.unparse(node.func.value).split(".")[-1] in {"client", "_client", "httpx"}
    }
    assert found == {("transport.py", "stream")}


def test_a_failed_request_shows_no_credential_and_no_client_text(tmp_path: Path) -> None:
    def fail(request: httpx.Request) -> httpx.Response:
        assert request.headers["api_key"] == SECRET
        raise httpx.ConnectError(f"PRIVATE {request.headers['api_key']}")

    receipt: dict[str, object] = {}
    with httpx.Client(transport=httpx.MockTransport(fail)) as client:
        exchange = Exchange(client, Archive(tmp_path / "raw"), GemiLimits(), Clock())
        with pytest.raises(TransportFailed, match="^transport$") as caught:
            exchange.send(ASK, receipt, credentials={"api_key": SECRET})
    shown = "".join(traceback.format_exception(caught.value))
    assert caught.value.kind == "ConnectError"
    assert SECRET not in shown + repr(receipt) and "PRIVATE" not in shown


def test_a_credential_cannot_replace_the_engines_own_headers(tmp_path: Path) -> None:
    seen: list[httpx.Headers] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers)
        return httpx.Response(200, content=b"{}")

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        Exchange(client, Archive(tmp_path / "raw"), GemiLimits(), Clock()).send(
            ASK, {}, credentials={"User-Agent": "other", "Accept-Encoding": "gzip"}
        )
    assert seen[0]["user-agent"] == USER_AGENT
    assert seen[0]["accept-encoding"] == "identity"


def test_the_run_budget_also_covers_the_wait_before_a_request(tmp_path: Path) -> None:
    clock = Clock()
    with httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, content=b"{}"))
    ) as client:
        exchange = Exchange(client, Archive(tmp_path / "raw"), GemiLimits(run_timeout=5), clock)
        exchange.pace()
        exchange.send(ASK, {})
        with pytest.raises(CollectionStopped, match="^time_budget$"):
            exchange.pace()  # eight a minute needs 7.5 s, more than the run has left
    assert clock.waits == []
