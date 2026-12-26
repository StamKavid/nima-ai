"""Reading an invented declaration: what is found, what is not, and where each line came from."""

from decimal import Decimal

import pypdfium2 as pdfium  # type: ignore[import-untyped]
import pytest

from nima.bids import BidError, document
from nima.bids.document import fold, from_pages, read_pdf
from nima.bids.requirements import Reading, read_requirements
from tests.bid_samples import TERMS, pdf


def read(*pages: str) -> Reading:
    return read_requirements(from_pages(list(pages)))


def test_a_pdf_is_read_with_its_pages() -> None:
    reading = read_requirements(read_pdf(pdf((*TERMS, ""))))
    assert (reading.pages, reading.unread_pages, reading.not_found) == (3, (3,), ())
    assert reading.found[0] == ("guarantee", "2.2.2", 1)
    assert [value for value, _ in reading.guarantee_amounts] == [Decimal("1000.00")]
    assert reading.validity == (6, "months")
    assert reading.nothing_required == ("financial",)
    assert {d.key: d.stage for d in reading.documents} == {
        "espd": "submit",
        "declaration": "submit",
        "guarantee": "submit",
        "compliance": "submit",
        "chamber": "hold",
        "iso_9001": "hold",
        "iso_27001": "hold",
        "iso_14001": "hold",
        "criminal_record": "award",
        "tax_clearance": "award",
    }
    wrapped = next(r for r in reading.requirements if r.quote.text.startswith("α) να έχουν"))
    assert wrapped.quote.text.endswith("συμβάσεις συναφείς με το αντικείμενο.")
    offer = next(r for r in reading.requirements if r.section == "technical_offer")
    assert (offer.exclusion, offer.quote.page) == (True, 2)


def test_folding_ignores_accents_and_latin_lookalikes() -> None:
    assert fold("Εγγύηση ΐ") == "ΕΓΓΥΗΣΗ Ι"
    assert fold("TEXNIKH") == "ΤΕΧΝΙΚΗ"


def test_contents_references_and_appendices_do_not_replace_the_section() -> None:
    reading = read(
        "2.2.2 Εγγύηση συμμετοχής .......... 9\n2.4.5 Χρόνος ισχύος των προσφορών\n........ 12",
        "2.2.2 της παρούσας ορίζει\n2.2.2 Εγγύηση συμμετοχής\nΠοσό 500 €.\n2.2.3 Άλλο\nx",
        "7.1 Εγγύηση συμμετοχής\nΠοσό 900 €.\nκαι άλλα\nκαι άλλα",
    )
    assert [str(value) for value, _ in reading.guarantee_amounts] == ["500"]
    assert "validity" in reading.not_found


def test_an_unusual_heading_and_an_empty_section_are_recognised() -> None:
    reading = read("2.4.3.2 Περιεχόμενα Φακέλου «Τεχνική Προσφορά»\nΚενό\n2.4.4 Άλλο\nx")
    assert (reading.found, reading.nothing_required) == (
        (("technical_offer", "2.4.3.2", 1),),
        ("technical_offer",),
    )
    assert reading.requirements == ()


def test_not_required_for_one_thing_does_not_hide_another() -> None:
    reading = read(
        "2.2.7 Πρότυπα διασφάλισης ποιότητας\n"
        "Δεν απαιτείται ISO 14001. Οι κατασκευαστές πρέπει να έχουν ISO 9001."
    )
    assert reading.nothing_required == ()
    assert [d.key for d in reading.documents] == ["iso_9001"]


def test_one_iso_prefix_can_name_several_standards() -> None:
    reading = read(
        "2.2.7 Πρότυπα διασφάλισης ποιότητας\n"
        "Απαιτούνται τα ISO 9001:2015, 14001:2015 και 20000-1:2018 και πιστοποιητικό HACCP."
    )
    assert [d.key for d in reading.documents] == ["haccp", "iso_9001", "iso_14001", "iso_20000"]


def test_a_table_of_lots_is_pointed_to_and_not_read_as_guarantees() -> None:
    table = "Α1 ΕΙΔΟΣ 10.000,00 € 200,00 €\nΑ2 ΕΙΔΟΣ 20.000,00 € 400,00 €"
    stated = read(f"2.2.2 Εγγύηση συμμετοχής\nΠοσό 600,00 €.\n{table}")
    assert [str(value) for value, _ in stated.guarantee_amounts] == ["600.00"]
    assert stated.guarantee_table_page == 1
    bare = read(f"2.2.2 Εγγύηση συμμετοχής\n{table}\nΑ3 30.000,00 €")
    assert (bare.guarantee_amounts, bare.guarantee_table_page) == ((), 1)


@pytest.mark.parametrize(
    ("clause", "amounts"),
    [
        ("ήτοι ποσό (4.500 € ≤ 2% * 225.000 €).", ["4500"]),
        ("ποσό € 1.250,50 για το τμήμα 1 και 300 ευρώ για το 2.", ["1250.50", "300"]),
        ("ποσοστό 2% της αξίας.", []),
    ],
)
def test_guarantee_amounts(clause: str, amounts: list[str]) -> None:
    reading = read(f"2.2.2 Εγγύηση συμμετοχής\n{clause}")
    assert sorted(str(v) for v, _ in reading.guarantee_amounts) == sorted(amounts)
    assert reading.guarantee_quote is not None


@pytest.mark.parametrize(
    ("clause", "expected"),
    [
        ("ισχύουν για πέντε μήνες.", (5, "months")),
        ("ισχύουν για 120 ημέρες.", (120, "days")),
        ("ισχύουν όσο ορίζει ο νόμος.", None),
    ],
)
def test_validity(clause: str, expected: object) -> None:
    assert read(f"2.4.5 Χρόνος ισχύος των προσφορών\n{clause}").validity == expected


def test_repeated_headers_are_dropped() -> None:
    pages = [f"Σελίδα {n}\nκείμενο {'αβγδε'[n]}" for n in range(5)]
    assert all("Σελίδα" not in line.text for line in from_pages(pages).lines)


def test_an_unreadable_or_oversized_document_stops(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(BidError, match="document_unreadable"):
        read_pdf(b"%PDF-1.7 broken")
    monkeypatch.setattr(document, "MAX_PAGES", 1)
    with pytest.raises(BidError, match="document_pages"):
        read_pdf(pdf(TERMS))


def test_the_sample_is_a_real_pdf() -> None:
    parsed = pdfium.PdfDocument(pdf(TERMS))
    try:
        assert len(parsed) == 2
    finally:
        parsed.close()
