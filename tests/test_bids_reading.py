"""Reading an invented declaration: what is found, what is not, and where each line came from."""

from decimal import Decimal

import pypdfium2 as pdfium  # type: ignore[import-untyped]
import pytest

from nima.bids import BidError, document
from nima.bids.document import fold, from_pages, read_pdf, rejoin
from nima.bids.items import paper_opening
from nima.bids.letters import right_letter
from nima.bids.requirements import Quote, Reading, documents_in, read_requirements
from nima.bids.timing import paragraphs_due_with_bid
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


def test_a_heading_that_lost_its_chapter_number_is_still_found() -> None:
    reading = read(
        "2.2.2 Εγγύηση συμμετοχής\nΠοσό 500 €.\n"
        ".4.5 Χρόνος ισχύος των προσφορών\nισχύουν για πέντε (5) μήνες.\n2.4.6 Λόγοι\nx"
    )
    assert reading.validity == (5, "months")
    assert reading.found == (("guarantee", "2.2.2", 1), ("validity", "2.4.5", 1))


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


WORKS = """Άρθρο 15: Εγγύηση συμμετοχής
15.1 Απαιτείται εγγυητική επιστολή, που ανέρχεται σε είκοσι χιλιάδες Ευρώ (20.000,00).
Άρθρο 16: Προκαταβολή
Άρθρο 19: Χρόνος ισχύος προσφορών
19.1 Η προσφορά δεσμεύει για διάστημα 10 μηνών. Δεν ζητείται παράταση.
Άρθρο 20: Δημοσιότητα
22.Β. Καταλληλότητα για την άσκηση της επαγγελματικής δραστηριότητας
Απαιτείται εγγραφή στο επαγγελματικό μητρώο, όπως στο
22.Γ απαίτηση.
22.Γ. Οικονομική και χρηματοοικονομική επάρκεια
Δεν απαιτείται.
22.ΣΤ. Στήριξη
Άρθρο 24 : Περιεχόμενο Φακέλου Προσφοράς
24.2 Ο ηλεκτρονικός υποφάκελος «Δικαιολογητικά Συμμετοχής» πρέπει, επί ποινή αποκλεισμού,
να περιέχει:
α) το ΕΕΕΣ.
β) την εγγύηση συμμετοχής.
γ) Υπεύθυνη δήλωση επί ποινή αποκλεισμού ότι έγινε αυτοψία.
24.3 Ο ηλεκτρονικός υποφάκελος «Οικονομική Προσφορά» περιέχει
το αρχείο.
24.4 Άλλα"""


def test_the_works_template_is_read_by_article_and_letter() -> None:
    reading = read(WORKS)
    assert [(key, number) for key, number, _ in reading.found] == [
        ("guarantee", "15"),
        ("suitability", "22.2"),
        ("financial", "22.3"),
        ("participation", "24.2"),
        ("financial_offer", "24.3"),
        ("validity", "19"),
    ]
    assert [str(value) for value, _ in reading.guarantee_amounts] == ["20000.00"]
    assert (reading.validity, reading.nothing_required) == ((10, "months"), ("financial",))
    assert {d.key for d in reading.documents if d.stage == "submit"} == {
        "espd",
        "guarantee",
        "declaration",
    }


SPACED = WORKS.replace("υποφάκελος", "υποφά κελος").replace("Συμμετοχής", "Συμμετοχή ς")


def test_spaces_inside_words_are_closed_with_the_words_of_the_document() -> None:
    filler = "Οι όροι συμμετοχή ς ισχύουν με το νόμο. Η συμμετοχή και μετο και εγγύηση.\n" * 20
    page = f"{filler}{SPACED}\nΗ εγγύ ηση με το ποσό.\nΗ άγνω στη λέξη."
    reading = read(*rejoin([page]))
    assert ("participation", "24.2", 1) in reading.found
    assert {d.key for d in reading.documents if d.stage == "submit"} == {
        "espd",
        "guarantee",
        "declaration",
    }
    # Two short words stay apart, and a word seen nowhere else is left as it was.
    assert rejoin([page])[0].endswith("Η εγγύηση με το ποσό.\nΗ άγνω στη λέξη.")
    assert rejoin([SPACED]) == [SPACED]


def test_what_always_goes_in_with_the_bid_is_never_for_the_winner_only() -> None:
    reading = read(
        "2.2.2 Εγγύηση συμμετοχής\nΚατατίθεται εγγυητική επιστολή συμμετοχής 500 €.\n"
        "2.2.9.2 Αποδεικτικά μέσα\nΥποβάλλεται το ΕΕΕΣ.\nΠροσκομίζεται ποινικό μητρώο."
    )
    assert "participation" in reading.not_found
    assert {d.key: d.stage for d in reading.documents} == {
        "guarantee": "submit",
        "espd": "submit",
        "criminal_record": "award",
    }


def test_text_stored_as_other_letters_stops() -> None:
    with pytest.raises(BidError, match="document_letters"):
        read_pdf(pdf(("Τα ςτοιχεία και δικαιολογθτικά για τθν ςυμμετοχι των προςφερόντων " * 3,)))


# What Word 2007 stores for each letter it draws in Calibri, and the widths that differ.
STORED = {"ς": "σ", "σ": "ς", "έ": "ζ", "ζ": "η", "η": "θ", "ή": "ι", "θ": "κ", "ύ": "φ"}
STORED |= {"ώ": "ϊ", "ϋ": "χ", "Η": "Θ", "Ι": "Λ", "Π": "Ρ", "Ρ": "\u03a2", "Έ": "Ζ"}
WIDTHS = {"ι": 270, "ή": 540, "κ": 460, "θ": 530, "ύ": 540, "φ": 650, "ϊ": 340, "ώ": 700}
WIDTHS |= {"Η": 620, "Θ": 660, "Ι": 250, "Λ": 570, "Π": 620, "Ρ": 520, "Έ": 640, "Σ": 460}
WIDTHS |= {"Τ": 490, "Κ": 520, "Μ": 850, "Φ": 760}
DRAWN = (
    "Έγγραφα της σύμβασης, εφόσον ζητηθούν: κάθε φορέας δηλώνει την ευρωπαϊκή καταγωγή.\n"
    "ΠΡΟΜΗΘΕΙΑ ΚΑΙ ΦΥΛΑΞΗ ΥΛΙΚΩΝ. Ο προϋπολογισμός και η χρήση."
)


def test_letters_word_2007_stored_wrongly_are_told_apart_by_their_width() -> None:
    pages = (DRAWN,)
    lines = read_pdf(pdf(pages, "ABCDEE+Calibri", STORED, WIDTHS)).lines
    assert "\n".join(line.text for line in lines) == pages[0]
    # The same fault in a font whose widths are not known still stops.
    with pytest.raises(BidError, match="document_letters"):
        read_pdf(pdf(pages, "Other", STORED, WIDTHS))


def test_a_width_decides_only_between_letters_that_share_a_code() -> None:
    assert [right_letter("κ", 0.46), right_letter("κ", 0.53)] == ["κ", "θ"]
    assert [right_letter(letter, 0.5) for letter in "αζ"] == ["α", "έ"]


def test_a_guarantee_stated_for_each_lot_in_its_own_sentence_is_kept_whole() -> None:
    lots = "".join(f"\nΓια την ομάδα {n}: εγγύηση ποσού {n}.000,00 €." for n in range(1, 7))
    reading = read(f"2.2.2 Εγγύηση συμμετοχής\nΚατατίθεται εγγύηση συμμετοχής.{lots}")
    assert [int(value) for value, _ in reading.guarantee_amounts] == [n * 1000 for n in range(1, 7)]
    assert reading.guarantee_table_page is None


TERMS_END = "2.4.5 Χρόνος ισχύος των προσφορών\nΈξι (6) μήνες."


def test_every_threat_of_exclusion_is_quoted_but_not_the_standing_text() -> None:
    reading = read(
        "2.4.1 Γενικοί όροι\nΥποβάλλεται επί ποινή αποκλεισμού υπεύθυνη δήλωση επίσκεψης.\n"
        "Οι όροι που ρητώς έχουν καθοριστεί επί ποινή αποκλεισμού στην παρούσα.\n"
        "Επί ποινή απαραδέκτου του ενδίκου βοηθήματος.\n"
        "Με ποινή απόρριψης υποβάλλονται:\nα) δείγματα\nβ) φυλλάδια\nγ) πίνακες."
    )
    assert [quote.text for quote in reading.exclusions] == [
        "2.4.1 Γενικοί όροι Υποβάλλεται επί ποινή αποκλεισμού υπεύθυνη δήλωση επίσκεψης.",
        "Με ποινή απόρριψης υποβάλλονται: α) δείγματα β) φυλλάδια γ) πίνακες.",
    ]
    assert [(d.key, d.stage) for d in reading.documents] == [("declaration", "submit")]


def test_annexes_are_searched_for_papers_and_forms_are_skipped() -> None:
    reading = read(
        TERMS_END,
        "ΠΑΡΑΡΤΗΜΑ Ι – Τεχνικές προδιαγραφές\nΟ χάλυβας ακολουθεί το ISO 1461.\n"
        "Είναι υποχρεωτική η προσκόμιση του πιστοποιητικού:\nΠιστοποιητικό σκυροδέματος.\n"
        "Θα επισυναφθεί υπεύθυνη δήλωση του κατασκευαστή.\n"
        "Θα επισυναφθεί υπεύθυνη δήλωση του κατασκευαστή.\n"
        "Ο ανάδοχος προσκομίζει πιστοποιητικό με την παραλαβή.\n"
        "Δεν απαιτούνται δείγματα.",
        "ΠΑΡΑΡΤΗΜΑ ΙΙ – ΕΕΕΣ\nΝα προσκομιστεί βεβαίωση.",
        "ΠΑΡΑΡΤΗΜΑ ΙΙΙ – Υπεύθυνη Δήλωση Γνώσης Συνθηκών\nΔηλώνω ότι.",
        "ΠΑΡΑΡΤΗΜΑ IV – Πίνακες\nΕυρωπαϊκό Ενιαίο Έγγραφο Σύμβασης\nΝα υποβληθεί βεβαίωση.",
    )
    assert [(quote.page, quote.text) for quote in reading.annex] == [
        (
            2,
            "Είναι υποχρεωτική η προσκόμιση του πιστοποιητικού: Πιστοποιητικό σκυροδέματος.",
        ),
        (2, "Θα επισυναφθεί υπεύθυνη δήλωση του κατασκευαστή."),
        (4, "ΠΑΡΑΡΤΗΜΑ ΙΙΙ – Υπεύθυνη Δήλωση Γνώσης Συνθηκών"),
    ]
    assert {d.key: d.stage for d in reading.documents} == {
        "certificate": "annex",
        "declaration": "annex",
        "manufacturer": "annex",
    }


def test_an_annex_with_specifications_is_read_even_if_it_holds_the_budget() -> None:
    title = "ΠΑΡΑΡΤΗΜΑ Ι – Τεχνικές Προδιαγραφές, Ενδεικτικός Προϋπολογισμός"
    asked = "\nΝα προσκομιστεί βεβαίωση του κατασκευαστή."
    assert len(read(TERMS_END, title + asked).annex) == 1
    assert read(TERMS_END, "ΠΑΡΑΡΤΗΜΑ Ι – Προϋπολογισμός" + asked).annex == ()


def test_a_named_certificate_in_an_annex_is_not_also_an_unnamed_one() -> None:
    reading = read(
        TERMS_END, "ΠΑΡΑΡΤΗΜΑ Ι\nΠροδιαγραφές\nΝα κατατεθεί πιστοποιητικό ISO 22000:2018."
    )
    assert [d.key for d in reading.documents] == ["iso_22000"]


def test_samples_due_only_when_asked_are_not_listed() -> None:
    heading = "2.4.3.2 Τεχνική προσφορά\n"
    later = read(heading + "Η αρχή καλεί για προσκόμιση δείγματος, εφόσον αυτό απαιτηθεί.")
    assert later.documents == ()
    assert [d.key for d in read(heading + "Υποβάλλονται δείγματα.").documents] == ["samples"]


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


def test_a_short_table_of_lots_does_not_give_budgets_as_guarantees() -> None:
    table = "Τμήμα 1 ΕΙΔΟΣ 31.000,00 € 620,00 € Τμήμα 2 ΕΙΔΟΣ 89.967,00 € 1.799,34 €"
    reading = read(f"2.2.2 Εγγύηση συμμετοχής\nΠοσοστό 2% της αξίας, ήτοι:\n{table}")
    assert (reading.guarantee_amounts, reading.guarantee_table_page) == ((), 1)
    lots = read("2.2.2 Εγγύηση συμμετοχής\nΠοσό 620,00 € για το τμήμα 1 και 1.799,34 € για το 2.")
    assert [str(value) for value, _ in lots.guarantee_amounts] == ["620.00", "1799.34"]


def test_a_row_number_under_a_euro_heading_is_not_a_guarantee() -> None:
    clause = (
        "2.2.2 Εγγύηση συμμετοχής\nΠοσό σύμφωνα με τον πίνακα\n"
        "α/α ΟΜΑΔΑ Εγγύηση συμμετοχής € Ολογράφως €\n1 ΟΜΑΔΑ Α 30.079,28 Τριάντα χιλιάδες"
    )
    reading = read(clause)
    assert (reading.guarantee_amounts, reading.guarantee_table_page) == ((), 1)
    stated = read("2.2.2 Εγγύηση συμμετοχής\nΠοσό € 50 για κάθε τμήμα.")
    assert [str(value) for value, _ in stated.guarantee_amounts] == ["50"]


@pytest.mark.parametrize(
    ("clause", "amounts"),
    [
        ("ήτοι ποσό (4.500 € ≤ 2% * 225.000 €).", ["4500"]),
        ("ποσό (2.629.03 €) με λάθος στην υποδιαστολή.", []),
        ("ποσό € 1.250,50 για το τμήμα 1 και 300 ευρώ για το 2.", ["1250.50", "300"]),
        ("ποσό των δύο χιλιάδων (2.000,00) ευρώ7.", ["2000.00"]),
        ("εντός του άρθρου (15) ευρώ δεν ορίζονται.", []),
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


def test_tabs_between_words_do_not_hide_a_heading(monkeypatch: pytest.MonkeyPatch) -> None:
    lines = "Άρθρο\t23:\tΑποδεικτικά\tμέσα\tκριτηρίων\nαπόσπασμα του ποινικού μητρώου"
    monkeypatch.setattr(pdfium.PdfTextPage, "get_text_bounded", lambda _: lines)
    reading = read_requirements(read_pdf(pdf(TERMS[:1])))
    assert reading.found == (("proof", "23", 1),)
    assert [(d.key, d.stage) for d in reading.documents] == [("criminal_record", "award")]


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


def test_papers_the_section_on_proof_wants_with_the_bid_are_not_left_for_later() -> None:
    timing = "Β.4 Οι φορείς προσκομίζουν κατά την υποβολή της προσφοράς τα έγγραφα της {} 2.2.7."
    terms, proof = TERMS
    changed = proof.replace("2.4.3.1", f"{timing.format('παραγράφου')}\n2.4.3.1", 1)
    documents = {d.key: d for d in read(terms, changed).documents}
    assert {key: d.stage for key, d in documents.items() if key.startswith("iso")} == {
        "iso_9001": "submit",
        "iso_27001": "submit",
        "iso_14001": "submit",
    }
    # The checklist shows both where the paper is described and where its timing is set.
    assert documents["iso_9001"].quotes[0].page == 1
    assert documents["iso_9001"].timing == Quote(2, timing.format("παραγράφου"))
    assert (documents["chamber"].stage, documents["chamber"].timing) == ("hold", None)


@pytest.mark.parametrize(
    ("clause", "numbers"),
    [
        (
            "Προσκομίζουν κατά την υποβολή της προσφοράς τα έγγραφα της παραγράφου 2.2.5. "
            "Υποβάλλουν μαζί με την προσφορά όσα αναφέρονται στην παράγραφο 2.2.6.",
            ("2.2.5", "2.2.6"),
        ),
        ("Για τις παραγράφους 2.2.5 και 2.2.6 προσκομίζουν βεβαίωση.", ()),
        ("Κατά την υποβολή της προσφοράς υποβάλλουν ΕΕΕΣ για την παράγραφο 2.2.5.", ()),
        ("Δεν προσκομίζουν κατά την υποβολή της προσφοράς τα της παραγράφου 2.2.5.", ()),
        ("Ο ανάδοχος προσκομίζει ό,τι κατά την υποβολή της προσφοράς η παράγραφος 2.2.5.", ()),
    ],
)
def test_only_a_plain_demand_moves_a_paragraph_to_the_bid(
    clause: str, numbers: tuple[str, ...]
) -> None:
    assert paragraphs_due_with_bid(clause) == numbers


def test_a_list_of_what_bidders_submit_in_an_annex_is_due_with_the_bid() -> None:
    listed = (
        "• Πιστοποιητικό ISO 9001:2015.\n"
        "• Κατάλογο (ποσό, ημερομηνίες, παραλήπτες δημόσιους ή ιδιωτικούς) με τις συμβάσεις.\n"
        "5. Τιμές και ISO 14001:2015."
    )
    bidders = "4.4 Οι οικονομικοί φορείς υποβάλλουν τα δικαιολογητικά της διακήρυξης."
    winner = "4.4 Ο ανάδοχος και οι προσφέροντες υποβάλλουν δικαιολογητικά."
    title = "ΠΑΡΑΡΤΗΜΑ Ι – Τεχνική περιγραφή"
    documents = {d.key: d for d in read(*TERMS, f"{title}\n{bidders}\n{listed}").documents}
    assert (documents["iso_9001"].stage, documents["references"].stage) == ("submit", "submit")
    assert documents["iso_9001"].timing == Quote(3, bidders)
    assert documents["iso_14001"].stage == "hold"
    later = {d.key: d.stage for d in read(*TERMS, f"{title}\n{winner}\n{listed}").documents}
    assert later["iso_9001"] == "hold"


@pytest.mark.parametrize(
    ("intro", "listed", "stage"),
    [
        (
            "Με την προσφορά οι οικονομικοί φορείς (υποψήφιοι Ανάδοχοι) θα πρέπει να καταθέσουν:",
            "• Φυλλάδια.\nΗ εγγύηση καλύπτει βλάβες.\n• Πιστοποιητικό ISO 9001:2015.",
            "submit",
        ),
        (
            "Οι δικαιούμενοι συμμετοχής υποβάλλουν μαζί με την προσφορά τους και τα εξής:",
            "α) Φυλλάδια.\nβ) Πιστοποιητικό ISO 9001:2015.",
            "submit",
        ),
        (  # two paragraphs that are not items end the list
            "Με την προσφορά τους οι προσφέροντες καταθέτουν:",
            "• Φυλλάδια.\nΆλλο κείμενο.\nΚαι άλλο.\n• Πιστοποιητικό ISO 9001:2015.",
            "hold",
        ),
        (  # another kind of marker starts something else
            "Με την προσφορά τους οι προσφέροντες καταθέτουν:",
            "• Φυλλάδια.\n4. Πιστοποιητικό ISO 9001:2015.",
            "hold",
        ),
        ("Ο ανάδοχος με την προσφορά του καταθέτει:", "• Πιστοποιητικό ISO 9001:2015.", "hold"),
        (
            "Με την προσφορά τους οι προσφέροντες καταθέτουν:",
            "Πιστοποιητικό ISO 9001:2015.",
            "hold",
        ),
        ("Με την προσφορά τους οι προσφέροντες καταθέτουν:", "", "hold"),
    ],
)
def test_a_list_filed_with_the_bid_is_due_with_the_bid(intro: str, listed: str, stage: str) -> None:
    annex = f"ΠΑΡΑΡΤΗΜΑ Ι – Τεχνική περιγραφή.\n{intro}\n{listed}"
    documents = {d.key: d for d in read(*TERMS, annex).documents}
    assert documents["iso_9001"].stage == stage
    assert (documents["iso_9001"].timing == Quote(3, intro)) == (stage == "submit")


def test_tax_and_social_clearance_can_share_a_phrase() -> None:
    both = {"tax_clearance", "social_clearance"}
    assert documents_in("πιστοποιητικά φορολογικής και ασφαλιστικής ενημερότητας").keys() == both
    assert documents_in("αποδεικτικά ασφαλιστικής και φορολογικής ενημερότητας").keys() == both


def test_a_trade_register_is_a_chamber_certificate() -> None:
    assert "chamber" in documents_in("Πιστοποιητικό του επαγγελματικού ή εμπορικού μητρώου.")


def test_a_listed_item_that_opens_with_a_paper_is_listed() -> None:
    reading = read(
        "2.4.3.1 Δικαιολογητικά Συμμετοχής\nπεριλαμβάνουν:\n"
        "α) Αίτηση συμμετοχής σε μορφή επιστολής.\nβ) Το ΕΕΕΣ.\n"
        "2.4.3.2 Τεχνική προσφορά\nΘα περιλαμβάνει:\n"
        "(α) Βεβαίωση συνεργασίας με τον οίκο.\n"
        "(β) Αναλυτική τεχνική περιγραφή των ειδών και τεχνικά φυλλάδια.\n"
        "(γ) Σύντομη περιγραφή του ελέγχου.\n(δ) Πίνακας Συμμόρφωσης.\n"
        "2.4.4 Άλλο\nx"
    )
    assert {d.key: (d.stage, len(d.quotes)) for d in reading.documents} == {
        "application": ("submit", 1),
        "espd": ("submit", 1),
        "attestation": ("submit", 1),
        "description": ("submit", 1),
        "leaflets": ("submit", 1),
        "compliance": ("submit", 1),
        "own_1": ("submit", 1),  # the second description is a paper of its own
    }


@pytest.mark.parametrize(
    "item",
    [
        "α) το τμήμα της σύμβασης που θα αναθέσουν σε τρίτους.",
        "α) ότι η αίτηση είναι αληθής.",
        "1) έλαβαν γνώση της έκθεσης.",
        "Η περιγραφή των ειδών βρίσκεται στη μελέτη.",
    ],
)
def test_a_statement_in_a_list_is_not_a_paper(item: str) -> None:
    assert paper_opening(item, {}) == {}
    assert read(f"2.4.3.2 Τεχνική προσφορά\n{item}\n2.4.4 Άλλο\nx").documents == ()
