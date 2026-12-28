"""Papers named by the opening words of a listed item, such as "α) Αίτηση συμμετοχής".

A buyer's list also holds statements and headings, so an item counts only when it opens with a kind
of paper. The label is the kind; the quote says which paper it is.
"""

import re

from nima.bids.document import fold

# key, Greek label, the word the item opens with on folded text
_KINDS = (
    ("application", "Αίτηση συμμετοχής", "ΑΙΤΗΣ"),
    ("attestation", "Βεβαίωση", "ΒΕΒΑΙΩΣ"),
    ("description", "Τεχνική ή άλλη περιγραφή", "ΠΕΡΙΓΡΑΦ"),
    ("report", "Έκθεση", "ΕΚΘΕΣ"),
    ("permit", "Άδεια", "ΑΔΕΙΑ"),
    ("form", "Έντυπο", "ΕΝΤΥΠΟ(?! ΟΙΚΟΝΟΜΙΚ)"),
    ("methodology", "Μεθοδολογία", r"ΜΕΘΟΔΟΛΟΓΙ(?!\w+ ΔΙΟΙΚΗΣ)"),
    ("plan", "Σχέδιο υλοποίησης ή χρονοδιάγραμμα", "ΣΧΕΔΙΟ ΥΛΟΠΟΙΗΣ|ΧΡΟΝΟΔΙΑΓΡΑΜΜ"),
    ("team", "Ομάδα έργου", "ΟΜΑΔΑΣ? (?:ΤΟΥ )?ΕΡΓΟΥ(?! ΘΑ| ΠΡΕΠΕΙ)"),
    ("org_chart", "Οργανόγραμμα", "ΟΡΓΑΝΟΓΡΑΜΜ"),
    ("insurance", "Ασφαλιστήριο συμβόλαιο", "ΑΣΦΑΛΙΣΤΗΡΙ"),
    ("turnover", "Στοιχεία κύκλου εργασιών", r"ΚΥΚΛΟΥ?Σ? ΕΡΓΑΣΙΩΝ"),
    ("table", "Πίνακας ή κατάλογος", "ΠΙΝΑΚ|ΚΑΤΑΛΟΓ|ΚΑΤΑΣΤΑΣ"),
)
ITEM_KEYS = frozenset(key for key, _, _ in _KINDS)
# Held by the company between bids; the others are written for one bid.
HELD_KEYS = frozenset({"permit", "insurance", "turnover"})
_MARKER = r"\s*(?:\(?(?:[Α-Ω]{1,4}|\d{1,2})[.)]|[•▪●➢✓\-–\u00ad\uf000-\uf0ff])\s*"
# After one of these the word is not what the item is: "α) περίληψη της έκθεσης", "ότι η αίτηση".
_NOT_THE_PAPER = r"(?!(?:ΟΤΙ|ΝΑ|ΜΕ|ΣΕ|ΑΠΟ|ΓΙΑ|ΣΥΜΦΩΝΑ|ΤΗΣ|ΤΟΥ|ΤΩΝ)\b)"
_OPENING = re.compile(
    rf"{_MARKER}(?:ΝΑ (?:ΚΑΤΑΤΕΘ|ΠΡΟΣΚΟΜΙΣΤ|ΥΠΟΒΛΗΘ)\w+ )?(?:ΑΝΤΙΓΡΑΦΟ (?:ΤΗΣ|ΤΟΥ|ΤΩΝ) )?"
    rf"(?:{_NOT_THE_PAPER}[Α-Ω]+\s+){{0,4}}?"
    rf"(?:{'|'.join(f'(?P<{key}>{word})' for key, _, word in _KINDS)})"
)
KIND_LABELS = {key: label for key, label, _ in _KINDS}
# A table of these is already named by its own rule.
_NAMED_TABLES = frozenset({"compliance", "references"})
_NAMED_ATTESTATIONS = frozenset({"chamber", "performance"})


def paper_opening(text: str, named: dict[str, str]) -> dict[str, str]:
    """Key and label of the paper an item opens with, unless a more exact rule named it."""
    match = _OPENING.match(fold(text))
    if match is None or match.lastgroup is None:
        return {}
    key = match.lastgroup
    if key == "table" and named.keys() & _NAMED_TABLES:
        return {}
    if key == "attestation" and named.keys() & _NAMED_ATTESTATIONS:
        return {}
    return {key: KIND_LABELS[key]}
