"""Papers wanted with the bid outside the standard list: criteria, specifications and annexes."""

import pytest

from nima.bids.annexes import asks_for_paper
from nima.bids.document import from_pages
from nima.bids.filed import demands, named_in_demand, named_in_list
from nima.bids.items import paper_opening
from nima.bids.match import PER_BID
from nima.bids.requirements import NeededDocument, Quote, documents_in, read_requirements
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
        ("Η Τεχνική Προσφορά θα πρέπει να περιέχει τη μεθοδολογία εκτέλεσης.", "methodology"),
        ("Στην προσφορά κατατίθεται μεθοδολογία σε τεχνική έκθεση.", "report"),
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
        ("7. Αποδεικτικά καλής εκτέλεσης των έργων.", {"performance"}),
        ("β) τη χώρα παραγωγής του προϊόντος.", {"origin"}),
        ("- Μεθοδολογία Διοίκησης του έργου.", {"organisation"}),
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


def test_what_the_winner_files_is_not_due_with_the_bid() -> None:
    note = (
        "Οι φορείς μεριμνούν να έχουν πιστοποιητικά ασφαλιστικής και φορολογικής ενημερότητας "
        "ώστε, εφόσον αναδειχθούν προσωρινοί ανάδοχοι, να τα υποβάλουν με τα λοιπά "
        "δικαιολογητικά κατακύρωσης."
    )
    section = "2.4.3.1 Δικαιολογητικά Συμμετοχής\nπεριλαμβάνουν:\n{}\n2.4.4 Άλλο\nx"
    assert needed(section.format(note)) == {}
    asked = "γ) αποδεικτικό φορολογικής ενημερότητας."
    assert needed(section.format(f"{asked}\n{note}"))["tax_clearance"].quotes == (Quote(1, asked),)


def test_the_law_on_the_form_of_leaflets_does_not_ask_for_them() -> None:
    section = "2.4.3.2 Τεχνική προσφορά\nΥποβάλλονται:\n{}\n2.4.4 Άλλο\nx"
    law = "• τα τεχνικά φυλλάδια και άλλα έντυπα, εταιρικά ή μη, με ειδικό τεχνικό περιεχόμενο"
    assert "leaflets" not in needed(section.format(law))
    assert "leaflets" in needed(section.format("• τα τεχνικά φυλλάδια των ειδών"))


def test_the_next_row_of_a_table_is_not_part_of_the_demand() -> None:
    row = "Αντίγραφο υποβάλλεται και με την τεχνική προσφορά 14 Νόμιμη εκπροσώπηση ΓΕΜΗ"
    assert demands(row) == ("Αντίγραφο υποβάλλεται και με την τεχνική προσφορά",)


def test_the_contract_on_personal_data_files_nothing() -> None:
    clause = (
        "Ο Υπεύθυνος Επεξεργασίας παρέχει άδεια για όσους δηλώθηκαν στην προσφορά του "
        "Εκτελούντος και ο κατάλογος επισυνάπτεται."
    )
    assert demands(clause) == ()


def test_an_example_in_brackets_is_not_a_paper_to_submit() -> None:
    assert not asks_for_paper("Πρόταση απαιτήσεων ανά είδος (π.χ. ISO 9001, σήμανση CE).")
    assert asks_for_paper("Απαιτείται πιστοποιητικό ποιότητας (π.χ. ISO 9001).")


def test_an_attestation_with_a_name_of_its_own_is_listed_once() -> None:
    registered = "4. Βεβαίωση εγγραφής στο οικείο Επαγγελματικό Μητρώο"
    assert paper_opening(registered, {"chamber": "x"}) == {}
    assert paper_opening(registered, {}).keys() == {"attestation"}


@pytest.mark.parametrize(
    ("item", "key"),
    [
        ("2. Έντυπο Αναλυτικής Τεχνικής Προσφοράς", "form"),
        ("Α) Μεθοδολογία", "methodology"),
        ("4) Σχέδιο υλοποίησης της Φάσης 1", "plan"),
        ("- Ομάδα έργου και προσόντα", "team"),
        ("- Οργανόγραμμα και τρόπος λειτουργίας", "org_chart"),
        ("4) Ασφαλιστήριο συμβόλαιο αστικής ευθύνης", "insurance"),
        ("2) Γενικό ετήσιο κύκλο εργασιών τριών ετών", "turnover"),
        ("5) Αντίγραφο της νόμιμης άδειας λειτουργίας", "permit"),
    ],
)
def test_the_opening_words_of_an_item_name_its_kind(item: str, key: str) -> None:
    assert paper_opening(item, {}).keys() == {key}


@pytest.mark.parametrize(
    "item",
    [
        "• Έντυπο οικονομικής προσφοράς",
        "Β. Ελάχιστο Προσωπικό Η ομάδα έργου θα πρέπει να έχει 6 άτομα",
        "- Μεθοδολογία Διοίκησης του έργου",
    ],
)
def test_the_price_form_a_rule_and_a_named_paper_open_nothing(item: str) -> None:
    assert paper_opening(item, {}) == {}


def test_ohsas_is_listed_unless_its_successor_is_named_beside_it() -> None:
    assert "iso_18001" in documents_in("Πιστοποιητικό OHSAS 18001:2007")
    either = documents_in("OHSAS 18001:2007 ή ISO 45001:2018")
    assert either.keys() == {"iso_45001"}


def test_papers_filed_beside_the_price_go_in_with_the_bid() -> None:
    found = needed(
        "2.4.4 Περιεχόμενα Φακέλου «Οικονομική Προσφορά»\nΗ τιμή δίνεται σε ευρώ.\n"
        "α) Τον αριθμό των εργαζομένων που θα απασχοληθούν.\n"
        "Επισυνάπτεται αντίγραφο της συλλογικής σύμβασης εργασίας.\n2.4.5 Άλλο\nx"
    )
    assert {key: d.stage for key, d in found.items()} == {
        "cost_analysis": "submit",
        "collective_agreement": "submit",
    }


def test_cases_of_the_section_on_proof_that_the_bid_list_points_to() -> None:
    pages = (
        "2.2.9.2 Αποδεικτικά μέσα\nB. 2. Προσκομίζουν βεβαίωση επιμελητηρίου.\n"
        "Β.3. Προσκομίζουν ισολογισμούς.\nΒ.6. Προσκομίζουν πιστοποιητικό ΓΕΜΗ.\n2.3 Άλλο\nx\n"
        "2.4.3.2 Τεχνική προσφορά\nΥποβάλλονται:\n{}\n2.4.4 Άλλο\nx"
    )
    item = "5. Τα δικαιολογητικά των περιπτώσεων Β.2 και Β.6 της παραγράφου 2.2.9.2 της παρούσας."
    found = needed(pages.format(item))
    stages = {key: d.stage for key, d in found.items()}
    assert stages == {"chamber": "submit", "company_registry": "submit", "accounts": "award"}
    assert found["chamber"].timing == Quote(1, item)
    other = needed(pages.format(item.replace("2.2.9.2", "2.2.9.1")))
    assert other["chamber"].stage == "award"


def test_a_short_invitation_lists_its_papers_for_a_person_to_date() -> None:
    body = (
        "{}\nΟ φάκελος περιέχει:\nα) Υπεύθυνη Δήλωση ότι:\n"
        "Υποβάλλονται αντίγραφα των συμβάσεων και βεβαιώσεις καλής εκτέλεσης.\n"
        "Ο ανάδοχος προσκομίζει άδεια λειτουργίας."
    )
    found = needed(body.format("ΠΡΟΣΚΛΗΣΗ"))
    assert {key: d.stage for key, d in found.items()} == dict.fromkeys(
        ("declaration", "contracts", "performance"), "annex"
    )
    assert needed(body.format("ΔΙΕΥΚΡΙΝΙΣΕΙΣ")) == {}
