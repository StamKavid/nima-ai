"""What the technical offer itself has to hold: its file, its chapters and its compliance tables."""

import pytest

from nima.bids.document import from_pages
from nima.bids.match import PER_BID
from nima.bids.offer import file_of_its_own
from nima.bids.requirements import read_requirements

TERMS = "2.4.5 Χρόνος ισχύος των προσφορών\nΈξι (6) μήνες."
ANNEX = "ΠΑΡΑΡΤΗΜΑ ΙΙΙ – Υπόδειγμα Τεχνικής Προσφοράς\n"


def submitted(*pages: str) -> list[tuple[str, str]]:
    found = read_requirements(from_pages([TERMS, *pages])).documents
    assert all(needed.stage == "submit" for needed in found)
    return [(needed.key, needed.quotes[0].text) for needed in found]


def test_each_chapter_of_the_contents_table_is_a_paper() -> None:
    assert submitted(
        ANNEX + "Α/Α ΚΕΦΑΛΑΙΟ Παράγραφος Διακήρυξης\n"
        "1\n"
        "Κατανόηση του περιβάλλοντος\n"
        "του Έργου §Π.1\n"
        "2 Μεθοδολογία υλοποίησης §Π.2\n"
        "3 Οργάνωση και διοίκηση §Π.3\n"
        "4 Παραρτήματα"
    ) == [
        ("methodology", "Μεθοδολογία υλοποίησης"),
        ("organisation", "Οργάνωση και διοίκηση"),
        ("own_1", "Κατανόηση του περιβάλλοντος του Έργου"),
    ]


def test_a_cell_that_names_an_annex_does_not_end_the_table_but_the_next_annex_does() -> None:
    assert submitted(
        ANNEX + "Περιεχόμενα Τεχνικής Προσφοράς\n"
        "Α/Α Τίτλος Ενότητας Σύμφωνα με\n"
        "παραγράφους:\n"
        "1 Αντίληψη του έργου\n"
        "1.1 Προσφερόμενες υπηρεσίες\n"
        "ΠΑΡΑΡΤΗΜΑ Ι:\n"
        "Παρ. 1.3\n"
        "2 Πίνακες Συμμόρφωσης ΠΑΡΑΡΤΗΜΑ ΙΙ",
        "ΠΑΡΑΡΤΗΜΑ IV – Υπόδειγμα Οικονομικής Προσφοράς\n3 Παραδοτέο δεύτερης φάσης",
    ) == [("compliance", "Πίνακες Συμμόρφωσης"), ("own_1", "Αντίληψη του έργου")]


def test_the_contents_can_be_a_short_list() -> None:
    assert submitted(
        "ΠΑΡΑΡΤΗΜΑ ΙV – ΠΕΡΙΕΧΟΜΕΝΑ ΤΕΧΝΙΚΗΣ ΠΡΟΣΦΟΡΑΣ\n"
        "Πίνακας περιεχομένων Τεχνικής Προσφοράς\n"
        "- Χρονοδιάγραμμα των κρατήσεων.\n"
        "- Προτεινόμενοι όροι ακύρωσης."
    ) == [("plan", "- Χρονοδιάγραμμα των κρατήσεων."), ("own_1", "- Προτεινόμενοι όροι ακύρωσης.")]


def test_a_statement_in_the_contents_is_one_more_declaration() -> None:
    assert submitted(
        ANNEX + "Ενότητα\nΠεριεχόμενο Αρχείο / σελίδες\n1 Δήλωση φιλοξενίας των δεδομένων ΝΑΙ"
    ) == [("declaration", "Δήλωση φιλοξενίας των δεδομένων")]


@pytest.mark.parametrize(
    "annex",
    [
        # The price form and the contract hold numbered tables too.
        "ΠΑΡΑΡΤΗΜΑ V – Υπόδειγμα Οικονομικής Προσφοράς\nΑ/Α ΕΝΟΤΗΤΑ\n1 Παράδοση",
        ANNEX + "Συμπληρώνεται το έντυπο της πλατφόρμας.",
    ],
)
def test_other_annexes_have_no_chapters(annex: str) -> None:
    assert submitted(annex) == []


def test_a_compliance_annex_goes_in_with_the_bid() -> None:
    title = "ΠΑΡΑΡΤΗΜΑ ΙΙ – Πίνακες Συμμόρφωσης"
    assert submitted(title + "\nΑ/Α ΠΡΟΔΙΑΓΡΑΦΗ ΑΠΑΙΤΗΣΗ ΑΠΑΝΤΗΣΗ") == [("compliance", title)]


@pytest.mark.parametrize(
    ("text", "wanted"),
    [
        (
            "Επειδή οι τεχνικές προδιαγραφές δεν μπορούν να αποτυπωθούν στις ειδικές φόρμες του "
            "συστήματος, οι οικονομικοί φορείς επισυνάπτουν αρχεία (τεχνική προσφορά προμηθευτή).",
            True,
        ),
        ("Η τεχνική προσφορά (που θα υποβληθεί ως επισυναπτόμενο αρχείο pdf) καλύπτει", True),
        ("Τα στοιχεία της Τεχνικής Προσφοράς υποβάλλονται σε μορφή αρχείου τύπου pdf.", True),
        (
            "Εφόσον οι τεχνικές προδιαγραφές δεν έχουν αποτυπωθεί στο σύνολό τους στις ειδικές "
            "φόρμες, ο προσφέρων επισυνάπτει τα σχετικά ηλεκτρονικά αρχεία (τεχνική προσφορά).",
            False,
        ),
        ("Το σύστημα παράγει ηλεκτρονικό αρχείο τεχνικής προσφοράς σε μορφή pdf.", False),
    ],
)
def test_the_technical_offer_can_be_a_file_of_its_own(text: str, wanted: bool) -> None:
    assert file_of_its_own(text) is wanted
    listed = submitted("2.4.3.2 Τεχνική προσφορά\n" + text)
    assert ("technical_offer" in dict(listed)) is wanted
    assert "technical_offer" in PER_BID


def test_a_document_without_annexes_has_no_chapters() -> None:
    found = read_requirements(from_pages(["Α/Α ΚΕΦΑΛΑΙΟ\n1 Έργο"]))
    assert found.documents == ()
