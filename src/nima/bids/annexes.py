"""Passages outside the standard sections that ask a bidder for something.

Two are collected: every paragraph that threatens exclusion, wherever it is, and the paragraphs of
the annexes that ask for a paper. They are quoted for a person to judge; an annex often mixes what
goes in with the bid and what the winner delivers later.
"""

import re

from nima.bids.document import Document, TextLine, fold

_TITLE = re.compile(r"ΠΑΡΑΡΤΗΜΑ\s*[-–]?\s*(?:[ΙVΧΑ-Ω]{1,5}\d?|\d{1,2})?\s*[΄'’]?\s*(?:[-–:.«]|$)")
# A form to complete that asks for no further paper, or the contract that follows the award.
_FORMS = re.compile(
    r"\bΕΕΕΣ\b|ΕΥΡΩΠΑΙΚΟ ΕΝΙΑΙΟ|ΕΓΓΥΗΤΙΚ|ΕΓΓΥΗΣΗΣ|ΣΧΕΔΙΟ|ΣΥΜΦΩΝΗΤΙΚΟ|ΠΡΟΣΩΠΙΚΩΝ ΔΕΔΟΜΕΝΩΝ"
    r"|ΦΥΣΙΚΩΝ ΠΡΟΣΩΠΩΝ|ΑΚΕΡΑΙΟΤΗΤΑΣ|ΟΙΚΟΝΟΜΙΚΗΣ ΠΡΟΣΦΟΡΑΣ|ΠΡΟΥΠΟΛΟΓΙΣΜΟΣ"
)
# An annex that also holds the specifications is read whatever else its title names.
_SPECIFICATIONS = re.compile(r"ΤΕΧΝΙΚ\w+ (?:ΠΡΟΔΙΑΓΡΑΦ|ΕΚΘΕΣ|ΠΕΡΙΓΡΑΦ)")
# The ΕΕΕΣ form is often attached without an annex title of its own.
_ESPD_FORM = re.compile(r"ΕΥΡΩΠΑΙΚΟ ΕΝΙΑΙΟ ΕΓΓΡΑΦΟ ΣΥΜΒΑΣΗΣ|ΜΕΡΟΣ Ι: ΠΛΗΡΟΦΟΡΙΕΣ")
_DECLARATION_FORM = re.compile(r"ΥΠΕΥΘΥΝ\w*(?:/\w+)? ΔΗΛΩΣ|\bΥ\.\s?Δ\.")
_EXCLUSION = re.compile(r"ΠΟΙΝΗ (?:ΑΠΟΚΛΕΙΣΜΟΥ|ΑΠΟΡΡΙΨΗΣ|ΑΠΑΡΑΔΕΚΤΟΥ)")
# The template's own list of rejection reasons, and the terms for going to court.
_STANDING = re.compile(r"ΡΗΤΩΣ\s+(?:ΕΧΟΥΝ\s+)?ΚΑΘΟΡΙΣΤΕΙ|ΕΝΔΙΚΟΥ ΒΟΗΘΗΜΑΤΟΣ")
_ASKS = re.compile(
    r"ΠΡΟΣΚΟΜΙ[ΖΣ]|ΥΠΟΒ[ΑΟ]Λ|ΕΠΙΣΥΝΑ[ΠΨΦ]|ΚΑΤΑΘΕ[ΣΤ]|ΚΑΤΑΤΕΘ|ΣΥΝΟΔΕΥ|ΔΙΑΘΕΤ|ΑΠΑΙΤ|ΠΡΟΣΚΟΜΗΣ"
)
_PAPER = re.compile(
    r"ΠΙΣΤΟΠΟΙΗΤΙΚ|ΒΕΒΑΙΩΣ|ΔΗΛΩΣ|ΦΥΛΛΑΔΙ|\bΔΕΙΓΜΑΤ|\bΔΕΙΓΜΑ\b|\bΑΔΕΙΑ[ΣΝ]?\b|\bΙSΟ\b"
)
# Not required, or only an example: "requirements for each kind (e.g. ISO, CE marking)".
_NOT_ASKED = re.compile(r"ΔΕΝ ΑΠΑΙΤ[^.;]*|\(Π\.\s?Χ\.[^)]*\)")
_AFTER_AWARD = re.compile(
    r"\bΑΝΑΔΟΧΟ|ΠΡΟΜΗΘΕΥΤΗΣ (?:ΘΑ|ΥΠΟΧΡΕ|ΟΦΕΙΛ)|ΠΑΡΑΛΑΒ|ΠΑΡΑΔΟΣ|ΤΙΜΟΛΟΓΙ|ΠΛΗΡΩΜ"
    r"|ΚΑΛΗΣ ΕΚΤΕΛΕΣΗΣ|ΔΗΛΩΣΗ (?:ΣΥΝΔΡΟΜΗΣ|ΣΥΜΜΕΤΟΧΗΣ)"
)
_BIDDER = re.compile(r"ΥΠΟΨΗΦΙ|ΠΡΟΣΦΕΡΟΝΤ|ΣΤΗΝ ΠΡΟΣΦΟΡΑ|ΜΕ ΤΗΝ ΠΡΟΣΦΟΡΑ|ΤΕΧΝΙΚΗ\w* ΠΡΟΣΦΟΡΑ")


def threatens_exclusion(text: str) -> bool:
    folded = fold(text)
    return _EXCLUSION.search(folded) is not None and _STANDING.search(folded) is None


def asks_for_paper(text: str) -> bool:
    folded = _NOT_ASKED.sub("", fold(text))
    if _PAPER.search(folded) is None or _ASKS.search(folded) is None:
        return False
    return _AFTER_AWARD.search(folded) is None or _BIDDER.search(folded) is not None


def declaration_form(text: str) -> bool:
    folded = fold(text)
    return _TITLE.match(folded) is not None and _DECLARATION_FORM.search(folded) is not None


def annex_blocks(document: Document, after_page: int) -> tuple[tuple[TextLine, ...], ...]:
    """Each annex that can ask for something, title first, after the bidding terms."""
    blocks: list[list[TextLine]] = []
    reading = False
    for number, line in enumerate(document.lines):
        if line.page <= after_page:
            continue
        folded = fold(line.text)
        if line.text.startswith(("ΠΑΡΑΡΤΗΜΑ", "Παράρτημα")) and _TITLE.match(folded):
            # A long title wraps, so its next line helps to say which annex this is.
            following = document.lines[number + 1 : number + 2]
            title = fold(" ".join(part.text for part in (line, *following)))
            reading = (
                _FORMS.search(title) is None
                or _DECLARATION_FORM.search(folded) is not None
                or _SPECIFICATIONS.search(folded) is not None
            )
            if reading:
                blocks.append([])
        elif _ESPD_FORM.match(folded):
            reading = False
        if reading:
            blocks[-1].append(line)
    return tuple(tuple(block) for block in blocks)
