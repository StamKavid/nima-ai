"""Papers no rule names: a listed item or a demand due with the bid keeps its own words."""

from collections.abc import Sequence

import pytest

from nima.bids.document import from_pages
from nima.bids.listed import OWN_KEY, files_papers, own_label, same_paper, wants_unnamed
from nima.bids.requirements import NeededDocument, read_requirements

OFFER = "2.4.3.2 Τεχνική προσφορά\n"
TERMS_END = "2.4.5 Χρόνος ισχύος των προσφορών\nΈξι (6) μήνες."


def documents(*pages: str) -> tuple[NeededDocument, ...]:
    return read_requirements(from_pages(list(pages))).documents


def own(*pages: str) -> list[str]:
    return [d.label for d in documents(*pages) if d.key.startswith(OWN_KEY)]


def keys(found: Sequence[NeededDocument]) -> set[str]:
    return {d.key for d in found if not d.key.startswith(OWN_KEY)}


def test_a_listed_paper_that_no_rule_names_is_kept_in_its_own_words() -> None:
    found = documents(
        OFFER + "Για τον τάπητα προσκομίζουν:\n"
        "1. Τεχνικό φυλλάδιο του συστήματος.\n"
        "2. Εργαστηριακός έλεγχος κατά DIN 18035-6.\n"
        "3. Γραπτή εγγύηση οκτώ ετών από τον οίκο κατασκευής."
    )
    assert [(d.key, d.label, d.stage) for d in found] == [
        ("leaflets", "Τεχνικά φυλλάδια", "submit"),
        ("own_1", "Εργαστηριακός έλεγχος κατά DIN 18035-6", "submit"),
        ("own_2", "Γραπτή εγγύηση οκτώ ετών από τον οίκο κατασκευής", "submit"),
    ]
    assert found[1].quotes[0].text.startswith("2. ")


def test_a_second_paper_of_the_same_kind_has_an_entry_of_its_own() -> None:
    found = documents(
        OFFER + "Προσκομίζουν:\n"
        "1. Πιστοποιητικό ISO 14001 του οίκου παραγωγής του τάπητα.\n"
        "2. Πιστοποιητικό ISO 14001 του εργοστασίου του χλοοτάπητα."
    )
    named, second = found
    assert (named.key, len(named.quotes)) == ("iso_14001", 1)
    assert second.label.endswith("του χλοοτάπητα")


def test_what_a_bidder_states_or_declares_is_not_a_paper() -> None:
    assert (
        own(
            OFFER + "Οι οικονομικοί φορείς αναφέρουν:\n"
            "α) το τμήμα που θα αναθέσουν σε τρίτους.\n"
            "Υποβάλλεται υπεύθυνη δήλωση ότι:\n"
            "α) έλαβαν γνώση των όρων.\n"
            "Ο φάκελος περιλαμβάνει:\n"
            "1. Υπεύθυνη δήλωση αποδοχής των όρων.\n"
            "2. Τα δικαιολογητικά των περιπτώσεων Β.2 και Β.6 της παραγράφου 2.2.9.2.\n"
            "3. Οποιοδήποτε επιπλέον στοιχείο τεκμηριώνει την προσφορά."
        )
        == []
    )


def test_what_a_listed_paper_holds_is_not_a_paper_of_its_own() -> None:
    assert own(
        OFFER + "Ο φάκελος περιλαμβάνει:\n"
        "1) Στοιχεία λιπαντικών, όπου θα αναφέρονται:\n"
        "α) η εμπορική ονομασία.\n"
        "β) η συσκευασία.\n"
        "2) Δελτία δεδομένων ασφαλείας."
    ) == ["Στοιχεία λιπαντικών, όπου θα αναφέρονται:", "Δελτία δεδομένων ασφαλείας"]


def test_a_list_ends_after_two_paragraphs_without_a_number() -> None:
    assert own(
        OFFER + "Ο φάκελος περιλαμβάνει:\n"
        "1. Δελτία δεδομένων ασφαλείας.\n"
        "Τα δελτία είναι στα ελληνικά.\n"
        "2. Σχέδια του προϊόντος.\n"
        "Η παράδοση γίνεται στον δήμο.\n"
        "Ισχύουν οι εξής ώρες.\n"
        "1. Πρωινό ωράριο.\n"
    ) == ["Δελτία δεδομένων ασφαλείας", "Σχέδια του προϊόντος"]


def test_a_list_in_an_annex_is_read_also_without_a_space_after_the_number() -> None:
    found = documents(
        OFFER + "Υποβάλλεται τεχνικό φυλλάδιο.\n" + TERMS_END,
        "ΠΑΡΑΡΤΗΜΑ Ι – Μελέτη\n"
        "Ο διαγωνιζόμενος πρέπει να παραδώσει με την Τεχνική Προσφορά τα παρακάτω:\n"
        "1)Δελτία δεδομένων ασφαλείας.\n"
        "2)Πιστοποιητικό ISO 9001 του οίκου.",
    )
    assert {d.key: d.stage for d in found} == {
        "leaflets": "submit",
        "iso_9001": "submit",
        "own_1": "submit",
    }
    assert {d.key for d in found if d.timing} == {"iso_9001", "own_1"}


def test_a_demand_that_no_rule_names_is_listed_once() -> None:
    demand = "Οι φορείς καταθέτουν με την προσφορά τους το ασφαλιστήριο αστικής ευθύνης"
    assert own(f"{demand}.\nΆλλο κείμενο.\n{demand} .") == [own_label(demand)]
    assert own(
        "Ο ανάδοχος εφόσον δεν έχει δικό του πρατήριο, θα καταθέσει με την προσφορά του "
        "κατάλογο με συνεργαζόμενα πρατήρια."
    )


def test_a_demand_with_a_name_keeps_it() -> None:
    found = documents(
        "Απαιτείται η προσκόμιση έγκρισης κατασκευαστή κατά την υποβολή της προσφοράς.\n"
        "Με την τεχνική προσφορά υποβάλλεται «Έντυπο Πρόσβασης» στο περιβάλλον."
    )
    assert keys(found) == {"approval", "form"}
    assert len(found) == 2


@pytest.mark.parametrize(
    "sentence",
    [
        "Οι οικονομικοί φορείς υποβάλλουν με την προσφορά τους τα ακόλουθα:",
        "Το αρχείο υποβάλλεται ηλεκτρονικά με την προσφορά.",
        "Η ανωτέρω βεβαίωση θα υποβληθεί με την τεχνική προσφορά.",
        "η οποία θα κατατεθεί με την προσφορά",
    ],
)
def test_template_sentences_and_pointers_are_not_papers(sentence: str) -> None:
    assert not wants_unnamed(sentence)


def test_a_passage_introduces_papers_only_when_it_says_they_are_filed() -> None:
    assert files_papers("Ο φάκελος περιλαμβάνει:")
    assert not files_papers("Η προσφορά απορρίπτεται εάν δεν υποβληθούν:")
    assert not files_papers("Ισχύουν τα εξής:")


def test_a_label_is_cut_at_a_word_and_repeats_compare_equal() -> None:
    label = own_label("1. " + "λέξη " * 40)
    assert label.endswith("λέξη…") and len(label) <= 91
    assert same_paper("Το ασφαλιστήριο, νόμιμο .") == same_paper("Το ασφαλιστηριο νόμιμο.")
