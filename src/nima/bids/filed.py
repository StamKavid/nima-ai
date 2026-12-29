"""Papers that a sentence or a list wants filed with the bid, wherever the tender says it.

Buyers ask for extra papers in the award criteria, in a specification or in an annex: "the supplier
files a list of customers with the bid". The demand itself says that a paper is meant, so words that
are too broad elsewhere, such as "permit" or "description", can name it here.
"""

import re

from nima.bids.document import fold
from nima.bids.items import KIND_LABELS

type Rules = tuple[tuple[str, str, re.Pattern[str]], ...]

# Exact enough for any item of a list of bid papers. Key, Greek label, pattern on folded text.
_IN_LISTS: Rules = tuple(
    (key, label, re.compile(pattern))
    for key, label, pattern in (
        ("cv", "Βιογραφικά σημειώματα", r"ΒΙΟΓΡΑΦΙΚ"),
        ("degree", "Τίτλοι σπουδών", r"\bΠΤΥΧΙ|ΤΙΤΛ\w+ ΣΠΟΥΔΩΝ"),
        ("tax_forms", "Φορολογικά έντυπα Ε3", r"\bΕ3\b"),
        (
            "performance",
            "Βεβαιώσεις καλής εκτέλεσης",
            r"(?:ΒΕΒΑΙΩΣ|ΠΙΣΤΟΠΟΙΗΤΙΚ|ΑΠΟΔΕΙΚΤΙΚ)\w*[^.]{0,25} ΚΑΛΗΣ ΕΚΤΕΛΕΣΗΣ",
        ),
        ("training", "Πρόγραμμα εκπαίδευσης", r"ΠΡΟΓΡΑΜΜΑ\w* ΕΚΠΑΙΔΕΥΣ"),
        ("network", "Δίκτυο εξυπηρέτησης", r"ΔΙΚΤΥΟ\w* (?:ΕΞΥΠΗΡΕΤΗΣ|ΣΥΝΕΡΓΕΙ)"),
        ("price_list", "Τιμοκατάλογος", r"ΤΙΜΟΚΑΤΑΛΟΓ"),
        (
            "organisation",
            "Πρόταση οργάνωσης και διοίκησης",
            r"ΠΡΟΤΑΣ\w+[^.]{0,40}(?:ΔΙΟΙΚΗΣ|ΟΡΓΑΝΩΣ)|ΜΕΘΟΔΟΛΟΓΙ\w+ ΔΙΟΙΚΗΣ"
            r"|ΟΡΓΑΝΩΣ\w+(?:, |/| ΚΑΙ )ΔΙΟΙΚΗΣ",
        ),
        ("origin", "Δήλωση χώρας παραγωγής", r"ΧΩΡΑΣ? (?:ΠΑΡΑΓΩΓΗΣ|ΚΑΤΑΓΩΓΗΣ|ΠΡΟΕΛΕΥΣΗΣ)"),
        ("contracts", "Αντίγραφα συμβάσεων", r"ΑΝΤΙΓΡΑΦ\w+ (?:ΤΩΝ )?ΣΥΜΒΑΣ"),
        ("type_approval", "Έγκριση τύπου", r"ΕΓΚΡΙΣ\w+ (?:ΕΚ )?ΤΥΠΟΥ"),
    )
)
_IN_DEMANDS: Rules = (
    *_IN_LISTS,
    ("authorisation", "Εξουσιοδότηση", re.compile(r"ΕΞΟΥΣΙΟΔΟΤΗΣ")),
    (
        "approval",
        "Έγκριση κατασκευαστή",
        re.compile(r"ΕΓΚΡΙΣ\w+ ΚΑΤΑΣΚΕΥΑΣΤ|ΠΙΣΤΟΠΟΙΗΤΙΚΟΥ? ΕΓΚΡΙΣΗΣ(?! ΤΥΠΟΥ)"),
    ),
    ("form", KIND_LABELS["form"], re.compile(r"«ΕΝΤΥΠΟ")),
    ("permit", KIND_LABELS["permit"], re.compile(r"\bΑΔΕΙ(?:ΑΣ?|ΕΣ)\b")),
    ("report", KIND_LABELS["report"], re.compile(r"\bΕΚΘΕΣ(?:Η|ΗΣ|ΕΙΣ)\b")),
    ("methodology", KIND_LABELS["methodology"], re.compile(r"ΜΕΘΟΔΟΛΟΓΙΑ(?![^.]{0,60}ΕΚΘΕΣ)")),
    (
        "description",
        KIND_LABELS["description"],
        re.compile(r"(?<!ΑΠΟ ΤΗΝ ΤΕΧΝΙΚΗ )\bΠΕΡΙΓΡΑΦ(?:ΗΣ?|ΕΣ)\b"),
    ),
)
# What goes in the folder of the price offer beside the price itself.
_WITH_PRICE: Rules = tuple(
    (key, label, re.compile(pattern))
    for key, label, pattern in (
        (
            "cost_analysis",
            "Ανάλυση οικονομικής προσφοράς (άρθρο 68 ν. 3863/2010)",
            r"ΠΙΝΑΚ\w+ ΑΝΑΛΥΣ\w+ (?:ΤΗΣ )?ΟΙΚΟΝΟΜΙΚ|ΑΡΙΘΜΟΣ? (?:ΤΩΝ )?ΕΡΓΑΖΟΜΕΝΩΝ ΠΟΥ ΘΑ ΑΠΑΣΧΟΛΗΘ",
        ),
        (
            "collective_agreement",
            "Αντίγραφο συλλογικής σύμβασης εργασίας",
            r"ΑΝΤΙΓΡΑΦ[^.]{0,40}ΣΥΛΛΟΓΙΚ\w+ ΣΥΜΒΑΣ|ΣΥΛΛΟΓΙΚ\w+ ΣΥΜΒΑΣ[^.]{0,90}ΑΝΤΙΓΡΑΦ",
        ),
    )
)
# Written or priced for one bid, so a company cannot hold them ready.
FILED_KEYS = frozenset({"training", "organisation", "price_list", "origin", "cost_analysis"})

# In a table the number of the next row ends the sentence: "με την τεχνική προσφορά 14 Νόμιμη".
_SENTENCE = re.compile(r"(?<=[^\d\s])[.;·]\)?\s|(?<=προσφορά) \d{1,2} (?=[Α-ΩΆ-Ώ][α-ωά-ώ])")
# PDF text runs a heading into the sentence below it. A capital article starts the sentence itself.
_SUBJECT = re.compile(
    r"\s(?=Οι? (?:υποψήφι|ανάδοχο|προμηθευτ|προσφέρ|συμμετέχ|οικονομικ|δικαιούμεν|[ΥΑΠΣΟΔ])\w+)"
)
_BID = (
    r"(?:(?:ΜΕ Τ|ΣΤ)ΗΝ (?:ΤΕΧΝΙΚΗ )?ΠΡΟΣΦΟΡΑ\b"
    r"|ΣΤΟΝ (?:ΥΠΟ)?ΦΑΚΕΛΟ «?ΤΕΧΝΙΚΗ ΠΡΟΣΦΟΡΑ"
    r"|ΚΑΤΑ ΤΗΝ ΥΠΟΒΟΛΗ ΤΗΣ (?:ΤΕΧΝΙΚΗΣ )?ΠΡΟΣΦΟΡΑΣ)"
)
_FILE = r"(?:ΥΠΟΒΑΛ|ΥΠΟΒΛΗΘ|ΠΡΟΣΚΟΜΙ|ΚΑΤΑΘΕ|ΚΑΤΑΤ[ΕΙ]Θ|ΕΠΙΣΥΝΑ|ΠΑΡΑΔΩΣ)"
_DEMAND = re.compile(
    rf"{_BID}[^.]{{0,120}}{_FILE}|{_FILE}[^.]{{0,120}}{_BID}"
    r"|ΤΕΧΝΙΚΗ ΠΡΟΣΦΟΡΑ (?:ΘΑ )?ΠΡΕΠΕΙ[^.]{0,30} ΝΑ (?:ΠΕΡΙΕΧΕΙ|ΠΕΡΙΛΑΜΒΑΝΕΙ)"
    r"|ΣΤΗΝ ΤΕΧΝΙΚΗ ΠΡΟΣΦΟΡΑ [^.]{0,30}ΠΕΡΙΛΑΜΒΑΝ[^.]{0,60}(?:ΠΕΡΙΓΡΑΦ|ΣΧΕΔΙ)"
)
# The template's own text on joint bids, subcontractors, borrowed capacity and the form of papers,
# and the contract on personal data, which speaks of what the bid already declared.
_STANDING = re.compile(
    r"\bΕΕΕΣ\b|\bΔΕΝ\b|ΠΕΡΙΠΤΩΣ|ΕΝΩΣΗΣ|ΥΠΕΡΓΟΛΑΒ|ΕΓΓΡΑΦΑ ΤΗΣ ΣΥΜΒΑΣΗΣ"
    r"|ΣΥΜΜΟΡΦΩΣΗΣ ΣΥΜΦΩΝΑ|\bΑΝΑΔΟΧΟΥ\b|ΥΠΕΥΘΥΝ\w+ ΕΠΕΞΕΡΓΑΣΙΑΣ|ΕΚΤΕΛΟΥΝΤ"
)
# "If they have no station of their own, they file a list" still wants the list.
_CONDITION = re.compile(r"ΕΦΟΣΟΝ ΔΕΝ [^.,]*,")
_LIST_DEMAND = re.compile(rf"(?:{_BID}[^.]*{_FILE}|{_FILE}[^.]*{_BID})[^.]*:$")
_SHORT_DEMAND = re.compile(rf"{_FILE}\w+[^.]{{0,60}}:$")
_PROMISE = re.compile(r"(?<=ΥΠΕΥΘΥΝΗ ΔΗΛΩΣΗ),? (?:ΟΤΙ|ΜΕ ΤΗΝ ΟΠΟΙΑ|ΣΤΗΝ ΟΠΟΙΑ)\b.*", re.DOTALL)
_DECLARATION = re.compile(r"\W*(?:[Α-Ω]{1,3}[.)]|\d{1,2}[.)])?\W*ΥΠΕΥΘΥΝΗ ΔΗΛΩΣΗ")
_REFERRED = re.compile(
    r"(?:ΔΙΚΑΙΟΛΟΓΗΤΙΚΑ|ΕΓΓΡΑΦΑ)[^.;]{0,30}(?:ΑΝΑΦΕΡΟΝΤΑΙ|ΖΗΤΟΥΝΤΑΙ)[^.;]{0,20}"
    r"ΠΑΡΑΓΡΑΦΟΥ?Σ? (\d+(?:\.\d+)+)"
)

_CASES = re.compile(
    r"ΔΙΚΑΙΟΛΟΓΗΤΙΚΑ ΤΩΝ ΠΕΡΙΠΤΩΣΕΩΝ ((?:Β\.\d+[, ]*(?:ΚΑΙ )?)+)ΤΗΣ ΠΑΡΑΓΡΑΦΟΥ (\d+(?:\.\d+)+)"
)
_CASE = re.compile(r"Β\.\s?\d+")
_FILES = re.compile(rf"\b{_FILE}")
_INVITATION = re.compile(r"\W*ΠΡΟΣΚΛΗΣΗ\b")
_OPENS_WITH_DECLARATION = re.compile(r"\W*(?:\w{1,3}[.)])?\W*ΥΠΕΥΘΥΝΗ ΔΗΛΩΣΗ")


def demands(text: str) -> tuple[str, ...]:
    """The sentences of a passage that want something filed with the bid."""
    return tuple(
        _without_heading(sentence)
        for sentence in _SENTENCE.split(text)
        if _DEMAND.search(fold(sentence))
        and not _STANDING.search(_CONDITION.sub("", fold(sentence)))
    )


def _without_heading(sentence: str) -> str:
    for subject in reversed(list(_SUBJECT.finditer(sentence))):
        if _DEMAND.search(fold(sentence[subject.end() :])):
            return sentence[subject.end() :]
    return sentence


def introduces_filed_list(text: str) -> bool:
    """Whether the list after this passage names papers to file with the bid."""
    folded = fold(text)
    return _LIST_DEMAND.search(folded) is not None and "ΑΝΑΔΟΧΟΣ" not in folded


def introduces_list(text: str) -> bool:
    """The same in the award criteria, where a paper is scored and so goes in with the bid."""
    return _SHORT_DEMAND.search(fold(text)) is not None


def paragraph_referred_to(text: str) -> str | None:
    """The paragraph whose papers an item of the list of bid papers points to."""
    match = _REFERRED.search(fold(text))
    return match[1] if match else None


def cases_referred_to(text: str) -> tuple[str, tuple[str, ...]] | None:
    """The paragraph on proof and its cases that an item points to: "B.2 and B.6 of 2.2.9.2"."""
    match = _CASES.search(fold(text))
    return (match[2], tuple(map(_case, _CASE.findall(match[1])))) if match else None


def case_opened_by(text: str) -> str | None:
    """The case of the section on proof that starts with this passage."""
    match = _CASE.match(fold(text).lstrip())
    return _case(match[0]) if match else None


def _case(found: str) -> str:
    return found.replace(" ", "")


def invites(title: str) -> bool:
    """Whether a line of the first page calls the document an invitation, not a declaration."""
    return _INVITATION.match(fold(title)) is not None


def asked_without_sections(text: str) -> bool:
    """Whether a passage of a short invitation, which has no standard sections, wants a paper."""
    folded = fold(text)
    if _OPENS_WITH_DECLARATION.match(folded):
        return True
    return _FILES.search(folded) is not None and "ΑΝΑΔΟΧΟ" not in folded


def named_with_price(text: str) -> dict[str, str]:
    return _named(text, _WITH_PRICE)


def without_promise(text: str) -> str:
    """A demand up to what its declaration promises, which can speak of papers nobody files."""
    return _PROMISE.sub("", fold(text))


def _named(text: str, rules: Rules) -> dict[str, str]:
    # A declaration can speak of a paper that is filed later or by somebody else.
    if _DECLARATION.match(fold(text)):
        return {}
    return {key: label for key, label, pattern in rules if pattern.search(fold(text))}


def named_in_list(text: str) -> dict[str, str]:
    return _named(text, _IN_LISTS)


def named_in_demand(text: str) -> dict[str, str]:
    return _named(text, _IN_DEMANDS)
