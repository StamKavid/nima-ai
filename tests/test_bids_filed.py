"""Papers wanted with the bid outside the standard list: criteria, specifications and annexes."""

import pytest

from nima.bids.document import from_pages
from nima.bids.filed import demands, named_in_demand, named_in_list
from nima.bids.match import PER_BID
from nima.bids.requirements import NeededDocument, Quote, read_requirements
from tests.bid_samples import TERMS


def needed(*pages: str) -> dict[str, NeededDocument]:
    return {d.key: d for d in read_requirements(from_pages(list(pages))).documents}


@pytest.mark.parametrize(
    ("sentence", "key"),
    [
        ("Ο προμηθευτής να παραδώσει με την προσφορά του κατάλογο πελατών.", "references"),
        ("Οι τιμοκατάλογοι προσκομίζονται κατά την υποβολή της προσφοράς.", "price_list"),
        ("Οι εξουσιοδοτήσεις θα υποβληθούν στην τεχνική προσφορά.", "authorisation"),
        ("Να υποβάλει στην προσφορά του πρόταση για το σχήμα διοίκησης.", "organisation"),
        ("Η Τεχνική Προσφορά θα πρέπει να περιέχει τη μεθοδολογία εκτέλεσης.", "report"),
        ("Στην τεχνική προσφορά να περιλαμβάνονται περιγραφές του εξοπλισμού.", "description"),
        ("Στον Φάκελο «Τεχνική Προσφορά» υποβάλλεται η άδεια κυκλοφορίας.", "permit"),
        ("Να κατατεθεί με την προσφορά πιστοποιητικό έγκρισης τύπου.", "type_approval"),
    ],
)
def test_a_sentence_that_files_a_paper_with_the_bid_names_it(sentence: str, key: str) -> None:
    found = needed(*TERMS, f"ΠΑΡΑΡΤΗΜΑ Ι – Μελέτη.\n{sentence}")
    assert (found[key].stage, found[key].quotes) == ("submit", (Quote(3, sentence),))


@pytest.mark.parametrize(
    "sentence",
    [
        "Οι εξουσιοδοτήσεις δεν υποβάλλονται με την προσφορά.",
        "Σε περίπτωση ένωσης υποβάλλεται με την προσφορά εξουσιοδότηση.",
        "Η άδεια του αναδόχου που κατατέθηκε με την προσφορά ισχύει.",
        "Ο ανάδοχος καταθέτει άδεια λειτουργίας.",
    ],
)
def test_standing_text_and_later_papers_are_not_demands(sentence: str) -> None:
    assert demands(sentence) == ()


def test_a_heading_or_a_source_beside_the_demand_is_not_a_paper() -> None:
    joined = "ΜΕΡΟΣ Β ΤΕΧΝΙΚΗ ΠΕΡΙΓΡΑΦΗ Οι προσφέροντες υποβάλλουν με την προσφορά τους άδεια."
    (sentence,) = demands(joined)
    assert sentence == "Οι προσφέροντες υποβάλλουν με την προσφορά τους άδεια."
    assert named_in_demand("όσα απαιτούνται από την Τεχνική Περιγραφή") == {}


def test_what_a_filed_declaration_promises_is_not_filed() -> None:
    promise = "Θα υποβάλει με την προσφορά του υπεύθυνη δήλωση ότι θα λάβει πιστοποίηση ISO 22000."
    found = needed(*TERMS, f"ΠΑΡΑΡΤΗΜΑ Ι – Μελέτη.\n{promise}")
    assert Quote(3, promise) in found["declaration"].quotes
    assert "iso_22000" not in found or found["iso_22000"].stage != "submit"


def test_papers_that_prove_an_award_criterion_go_in_with_the_bid() -> None:
    criteria = (
        "2.3.1 Κριτήριο ανάθεσης\nΓια την τεκμηρίωση θα υποβληθούν:\n"
        "• Πίνακας της ομάδας έργου.\n• Σύντομα βιογραφικά.\n2.3.2 Άλλο\nx"
    )
    found = needed(criteria)
    assert {key: d.stage for key, d in found.items()} == {"table": "submit", "cv": "submit"}
    assert found["cv"].timing == Quote(1, "Για την τεκμηρίωση θα υποβληθούν:")


def test_a_paragraph_the_list_of_bid_papers_points_to_is_due_with_the_bid() -> None:
    pages = (
        "2.2.6 Τεχνική και επαγγελματική ικανότητα\n"
        "Προσκομίζουν βεβαιώσεις καλής εκτέλεσης.\n2.2.7 Άλλο\nx\n"
        "2.4.3.1 Δικαιολογητικά Συμμετοχής\nπεριλαμβάνουν:\n{item}\n"
        "δ) Δηλώσεις Ε3 τριών ετών.\n2.4.4 Άλλο\nx"
    )
    item = "γ) τα δικαιολογητικά που αναφέρονται στην παράγραφο 2.2.6."
    found = needed(pages.format(item=item))
    assert (found["performance"].stage, found["performance"].timing) == ("submit", Quote(1, item))
    assert found["tax_forms"].stage == "submit"
    assert "performance" not in needed(pages.format(item="γ) το ΕΕΕΣ."))


@pytest.mark.parametrize(
    ("item", "keys"),
    [
        ("• Αντίγραφο πτυχίου μηχανικού.", {"degree"}),
        ("• Δίκτυο εξυπηρέτησης.", {"network"}),
        ("• Πρόγραμμα εκπαίδευσης.", {"training"}),
        ("• Εγγύηση καλής εκτέλεσης.", set()),
        ("• Υπεύθυνη δήλωση ότι τα βιογραφικά είναι ακριβή.", set()),
    ],
)
def test_an_item_of_a_list_names_its_paper(item: str, keys: set[str]) -> None:
    assert named_in_list(item).keys() == keys


def test_a_listed_item_can_open_with_the_demand() -> None:
    found = needed(
        "2.4.3.2 Τεχνική προσφορά\nΠεριλαμβάνει:\n"
        "8. Να κατατεθεί άδεια λειτουργίας του συνεργείου.\n2.4.4 Άλλο\nx"
    )
    assert found["permit"].stage == "submit"


def test_a_paper_written_for_one_bid_is_prepared_not_missing() -> None:
    assert {"training", "organisation", "price_list"} <= PER_BID
    assert "cv" not in PER_BID
