"""The bid commands end to end over a mocked KIMDIS, plus the inputs they refuse."""

import json
import re
import stat
from collections.abc import Callable
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import pytest

from nima.__main__ import main
from nima.bids import BidError, cli, fetch
from nima.bids.company import MAX_BYTES, parse_company, read_company
from nima.bids.fetch import BidLimits, Source
from nima.sources.kimdis_notices import ATHENS, InvalidNotice, parse_notice, parse_page
from tests.bid_samples import REFERENCE, TERMS, TITLE, company, notice, page, pdf
from tests.test_collection import Clock

NOW = datetime(2026, 12, 26, 12, 0, tzinfo=ATHENS)
WINDOW = (date(2026, 12, 12), date(2026, 12, 26))
type Handler = Callable[[httpx.Request], httpx.Response]


def answers(document: bytes | None = None, **changes: object) -> Handler:
    def handle(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, content=pdf(TERMS) if document is None else document)
        return httpx.Response(200, content=page(notice(**changes)))

    return handle


@pytest.fixture
def kimdis(monkeypatch: pytest.MonkeyPatch) -> Callable[[Handler], None]:
    def install(handle: Handler) -> None:
        monkeypatch.setattr(
            cli, "source_client", lambda: httpx.Client(transport=httpx.MockTransport(handle))
        )
        monkeypatch.setattr(fetch, "SystemClock", Clock)

    return install


@pytest.fixture
def ask(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Callable[..., tuple[int, Any]]:
    (tmp_path / "company.json").write_bytes(company())

    def run(*argv: str) -> tuple[int, Any]:
        code = cli.run([*argv, "--archive-dir", str(tmp_path / "raw")], now=NOW)
        return code, json.loads(capsys.readouterr().out)

    return run


def draft_args(tmp_path: Path, reference: str = REFERENCE) -> tuple[str, ...]:
    return (
        "draft",
        reference,
        "--company",
        str(tmp_path / "company.json"),
        "--output",
        str(tmp_path / "bid.html"),
    )


def test_find_keeps_only_open_tenders_that_fit(
    kimdis: Callable[[Handler], None], ask: Callable[..., tuple[int, Any]]
) -> None:
    asked: list[dict[str, object]] = []
    others = [
        notice(referenceNumber="26PROC000000002", cancelled=True),
        notice(referenceNumber="26PROC000000003", noticeType={"value": "Προκήρυξη"}),
        notice(referenceNumber="26PROC000000004", finalSubmissionDate="2026-12-26T11:00:00"),
        notice(referenceNumber="26PROC000000005", finalSubmissionDate=None),
        notice(referenceNumber="26PROC000000006", objectDetails=[]),
        notice(referenceNumber="26PROC000000007", nutsCodes=None),
        notice(referenceNumber="26PROC000000008", totalCostWithoutVAT=None),
        notice(referenceNumber="26PROC000000009", totalCostWithoutVAT=900000),
        notice(title=None),
    ]

    def handle(request: httpx.Request) -> httpx.Response:
        asked.append(json.loads(request.content))
        first = request.url.params["page"] == "0"
        content = page(notice(), last=False, total=10) if first else page(*others, total=10)
        return httpx.Response(200, content=content)

    kimdis(handle)
    filters = ("--cpv", "48", "--region", "EL5", "--min-budget", "1000", "--max-budget", "60000")
    code, result = ask("find", *filters)
    assert code == 0
    assert (result["status"], result["matching"], result["unreadable_notices"]) == (
        "completed",
        1,
        1,
    )
    assert result["tenders"][0]["reference"] == REFERENCE
    assert result["tenders"][0]["budget_without_vat"] == "50000.5"
    assert asked[0] == {
        "dateFrom": "2026-12-12",
        "dateTo": "2026-12-26",
        "procedureType": "1",
        "finalDateFrom": "2026-12-26 12:00",
        "totalCostFrom": 1000.0,
        "totalCostTo": 60000.0,
    }


def test_draft_quotes_the_tender_and_leaves_unknown_facts_blank(
    kimdis: Callable[[Handler], None], ask: Callable[..., tuple[int, Any]], tmp_path: Path
) -> None:
    kimdis(answers())
    code, result = ask(*draft_args(tmp_path))
    assert code == 0
    assert result["documents"]["iso_9001"] == "ready"
    assert result["documents"]["iso_27001"] == "expires"
    assert result["documents"]["iso_14001"] == "missing"
    assert result["documents"]["compliance"] == "prepare"
    output = tmp_path / "bid.html"
    assert stat.S_IMODE(output.stat().st_mode) == 0o600
    html = output.read_text()
    assert "Προμήθεια λογισμικού &lt;δοκιμή&gt;" in html
    assert "<δοκιμή>" not in html
    assert "ΕΠΙΝΟΗΜΕΝΗ &amp; ΣΙΑ ΙΚΕ" in html
    assert '<mark class="blank">[ΑΦΜ]</mark>' in html
    assert '<mark class="blank">[ΤΙΜΗ]</mark>' in html
    assert "Η εταιρεία διαθέτει: Νέο ISO 9001, ισχύει έως 31/01/2028." in html
    assert "Λήγει πριν από την προθεσμία" in html
    assert "κρατήστε όσες ταιριάζουν" in html
    assert html.index("Συναφές έργο") < html.index("Παλιό έργο")
    assert "50.000,50 €" in html
    assert "2,5" in html
    assert re.search(r"\$[a-z_]+", html) is None
    again, failure = ask(*draft_args(tmp_path))
    assert (again, failure["failure"]) == (1, "output")
    assert output.read_text() == html


LOTS = "2.2.2 Εγγύηση συμμετοχής\nΑ1 10.000 € 200 €\nΑ2 20.000 € 400 €\nΑ3 30.000 € 600 €"


def test_a_draft_shows_what_can_reject_the_bid_and_what_the_annexes_ask(
    kimdis: Callable[[Handler], None], ask: Callable[..., tuple[int, Any]], tmp_path: Path
) -> None:
    (tmp_path / "company.json").write_bytes(company())
    threat = "Επί ποινή αποκλεισμού υποβάλλεται υπεύθυνη δήλωση επίσκεψης."
    annex = "ΠΑΡΑΡΤΗΜΑ Ι\nΠροδιαγραφές\nΝα προσκομιστεί βεβαίωση του κατασκευαστή <α>."
    kimdis(answers(pdf((*TERMS, threat, annex))))
    code, result = ask(*draft_args(tmp_path))
    assert (code, result["documents"]["manufacturer"]) == (0, "prepare")
    html = (tmp_path / "bid.html").read_text()
    # Once in the checklist row of the declaration and once in the list of threats.
    assert html.count(f"<q>{threat}</q>") == 2
    assert "Αναφέρεται σε παράρτημα" in html
    assert "βεβαίωση του κατασκευαστή &lt;α&gt;." in html


def test_a_draft_shows_where_the_tender_asks_for_a_paper_with_the_bid(
    kimdis: Callable[[Handler], None], ask: Callable[..., tuple[int, Any]], tmp_path: Path
) -> None:
    (tmp_path / "company.json").write_bytes(company())
    timing = "Προσκομίζουν κατά την υποβολή της προσφοράς τα έγγραφα της παραγράφου 2.2.4 <α>."
    terms, proof = TERMS
    changed = proof.replace("2.4.3.1", f"{timing}\n2.4.3.1", 1)
    kimdis(answers(pdf((terms, changed))))
    code, _ = ask(*draft_args(tmp_path))
    assert code == 0
    html = (tmp_path / "bid.html").read_text()
    shown = timing.replace("<α>", "&lt;α&gt;")
    assert f'Υποβάλλεται με την προσφορά<br><q>{shown}</q> <span class="page">σελ. 2' in html


def test_a_draft_quotes_every_paper_named_only_by_its_kind(
    kimdis: Callable[[Handler], None], ask: Callable[..., tuple[int, Any]], tmp_path: Path
) -> None:
    (tmp_path / "company.json").write_bytes(company())
    items = (
        "2.4.3.2 Τεχνική προσφορά\n1) Περιγραφή της ομάδας.\n2) Περιγραφή του ελέγχου.\n3) Άδεια."
    )
    kimdis(answers(pdf((TERMS[0], items))))
    code, result = ask(*draft_args(tmp_path))
    documents = result["documents"]
    assert (code, documents["description"], documents["permit"]) == (0, "prepare", "missing")
    checklist = (tmp_path / "bid.html").read_text().split("Τεχνική ή άλλη περιγραφή", 1)[1]
    row = checklist.split("</tr>", 1)[0]
    assert "Περιγραφή της ομάδας." in row
    assert "Περιγραφή του ελέγχου." in row
    assert "ακόμη σημεία" not in row


def test_a_draft_says_what_it_could_not_read(
    kimdis: Callable[[Handler], None], ask: Callable[..., tuple[int, Any]], tmp_path: Path
) -> None:
    (tmp_path / "company.json").write_bytes(company(contracts=[], documents=[]))
    kimdis(
        answers(
            pdf(("", LOTS)), finalSubmissionDate=None, totalCostWithoutVAT=None, objectDetails=None
        )
    )
    code, result = ask(*draft_args(tmp_path))
    assert (code, result["unread_pages"], len(result["sections_not_found"])) == (0, 1, 9)
    html = (tmp_path / "bid.html").read_text()
    for text in ("Σελίδες χωρίς αναγνώσιμο κείμενο", "Δεν βρέθηκαν στο έγγραφο οι ενότητες"):
        assert text in html
    assert "[ΙΣΧΥΣ ΠΡΟΣΦΟΡΑΣ]" in html
    assert "δείτε τον πίνακα στη σελ. 2" in html
    assert "ΣΥΜΠΛΗΡΩΣΤΕ συναφείς συμβάσεις" in html


@pytest.mark.parametrize(
    ("handle", "failure"),
    [
        (answers(b"<html>not a document</html>"), "document_format"),
        (answers(pdf(("Πρόσκληση σε ελεύθερη μορφή " * 3, ""))), "terms_not_found"),
        (answers(referenceNumber="26PROC000000009"), "notice_not_found"),
        (lambda _: httpx.Response(200, content=b"{}"), "source_response"),
        (lambda _: httpx.Response(403), "source_status"),
        (lambda _: httpx.Response(429), "source_rate_limit"),
    ],
)
def test_a_bad_answer_stops_without_a_draft(
    handle: Handler,
    failure: str,
    kimdis: Callable[[Handler], None],
    ask: Callable[..., tuple[int, Any]],
    tmp_path: Path,
) -> None:
    kimdis(handle)
    assert ask(*draft_args(tmp_path)) == (1, {"status": "failed", "failure": failure})
    assert not (tmp_path / "bid.html").exists()


@pytest.mark.parametrize(
    "argv",
    [
        ("find", "--published-within", "0"),
        ("find", "--min-budget", "cheap"),
        ("find", "--max-budget", "-1"),
        ("unknown",),
        ("draft", "../../etc", "--company", "c", "--output", "o"),
    ],
)
def test_bad_input_is_refused(argv: tuple[str, ...], ask: Callable[..., tuple[int, Any]]) -> None:
    assert ask(*argv) == (2, {"status": "failed", "failure": "input"})


def test_a_run_needs_a_stated_route(
    ask: Callable[..., tuple[int, Any]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("NIMA_SOURCE_ROUTE")
    assert ask("find") == (2, {"status": "failed", "failure": "source_route_required"})


def test_help_interrupt_and_dispatch(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    assert main(["bids", "--help"]) == 0
    assert "draft" in capsys.readouterr().out

    def stop() -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "source_client", stop)
    assert cli.run(["find"], now=NOW) == 130


def source(tmp_path: Path, handle: Handler, limits: BidLimits | None = None) -> Source:
    client = httpx.Client(transport=httpx.MockTransport(handle))
    return Source(client, tmp_path / "raw", limits=limits, clock=Clock())


def test_a_temporary_error_is_retried_and_every_attempt_recorded(tmp_path: Path) -> None:
    replies = iter([httpx.Response(502), httpx.Response(200, content=page(notice()))])
    found = source(tmp_path, lambda _: next(replies)).search(WINDOW, NOW)
    assert (len(found.notices), found.complete) == (1, True)
    manifest = json.loads(next((tmp_path / "raw").glob("runs/*/manifest.json")).read_text())
    assert [item["status"] for item in manifest["attempts"]] == [502, 200]


def test_a_lasting_error_gives_up(tmp_path: Path) -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("private detail", request=request)

    with pytest.raises(BidError, match="source_transport"):
        source(tmp_path / "a", refuse).search(WINDOW, NOW)
    with pytest.raises(BidError, match="source_status"):
        source(tmp_path / "b", lambda _: httpx.Response(503)).search(WINDOW, NOW)


def test_a_long_search_is_partial_and_a_bad_window_is_refused(tmp_path: Path) -> None:
    endless = source(tmp_path, lambda _: httpx.Response(200, content=page(notice(), last=False)))
    assert endless.search(WINDOW, NOW, max_pages=2).complete is False
    with pytest.raises(BidError, match="input"):
        endless.search((WINDOW[1], WINDOW[1] - timedelta(days=1)), NOW)


def test_an_unusable_archive_stops_before_any_request(tmp_path: Path) -> None:
    (tmp_path / "raw").write_text("a file, not a folder")
    with pytest.raises(BidError, match="archive"):
        source(tmp_path, answers())


@pytest.mark.parametrize(
    "changes",
    [
        {"version": "other"},
        {"name": " "},
        {"surprise": 1},
        {"documents": {}},
        {"documents": [{"type": "unknown", "title": "x"}]},
        {"documents": [{"type": "chamber", "title": "x", "valid_until": "soon"}]},
        {"contracts": [{"title": "x", "client": "y", "year": "2025"}]},
        {"contracts": [{"title": "x", "client": "y", "year": 2025, "amount": "NaN"}]},
        {"contracts": [{"title": "x", "client": "y", "year": 2025, "amount": "many"}]},
    ],
)
def test_a_wrong_profile_is_refused(changes: dict[str, object]) -> None:
    with pytest.raises(BidError, match="company_profile"):
        parse_company(company(**changes))


def test_a_missing_or_huge_profile_is_refused(tmp_path: Path) -> None:
    with pytest.raises(BidError, match="company_profile"):
        read_company(tmp_path / "none.json")
    (tmp_path / "huge.json").write_bytes(b" " * (MAX_BYTES + 1))
    with pytest.raises(BidError, match="company_profile"):
        read_company(tmp_path / "huge.json")


def as_read(**changes: object) -> object:
    return json.loads(json.dumps(notice(**changes)), parse_float=Decimal)


def test_a_notice_keeps_exact_money_and_greek_text() -> None:
    read = parse_notice(as_read())
    assert (read.title, read.budget_without_vat) == (TITLE, Decimal("50000.5"))
    assert (read.lines[0].quantity, read.regions) == (Decimal("2.5"), ("EL52",))


@pytest.mark.parametrize(
    "changes",
    [
        {"referenceNumber": "26PROC1"},
        {"cancelled": "no"},
        {"title": 5},
        {"organization": []},
        {"objectDetails": {}},
        {"totalCostWithoutVAT": True},
        {"totalCostWithoutVAT": -1},
        {"finalSubmissionDate": "tomorrow"},
    ],
)
def test_a_notice_is_never_guessed(changes: dict[str, object]) -> None:
    with pytest.raises(InvalidNotice):
        parse_notice(as_read(**changes))


def test_a_page_that_is_not_json_or_has_another_shape_is_refused() -> None:
    for raw in (b"<html>", b"[]", b'{"content": [], "last": 1, "totalElements": 0}'):
        with pytest.raises(InvalidNotice):
            parse_page(raw)


def test_a_deadline_with_an_offset_becomes_greek_time() -> None:
    read = parse_notice(as_read(finalSubmissionDate="2027-01-15T12:00:00+00:00"))
    assert read.deadline == datetime(2027, 1, 15, 14, 0, tzinfo=ATHENS)
