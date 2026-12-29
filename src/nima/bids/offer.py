"""What the technical offer itself has to hold: its table of contents and its form.

Some buyers fix the chapters of the technical offer in an annex, as a table or a short list. A
bidder writes each chapter, so each one is a paper of the bid. Others only say that the technical
offer goes in as a file of its own, because the form of the system cannot hold it.
"""

import re
from itertools import pairwise

from nima.bids.document import Document, TextLine, fold

# A title of an annex. "ΠΑΡΑΡΤΗΜΑ Ι:" alone is a cell of the table that points to it.
_TITLE = re.compile(r"(?:ΠΑΡΑΡΤΗΜΑ|Παράρτημα)\s+\S+\s*[-–:.]\s*\w")
_OFFER = r"ΤΕΧΝΙΚ\w+ ΠΡΟΣΦΟΡ\w+"
_CONTENTS_ANNEX = re.compile(
    rf"(?:ΥΠΟΔΕΙΓΜ|ΠΕΡΙΕΧΟΜΕΝ|ΔΟΜΗ|ΔΙΑΡΘΡΩΣ)\w*[^.]{{0,30}} {_OFFER}(?!.*ΟΙΚΟΝΟΜΙΚ)"
)
_CONTENTS_HEADING = re.compile(rf"\bΠΕΡΙΕΧΟΜΕΝ\w+ (?:ΤΗΣ )?{_OFFER}\W*$")
_COLUMNS = re.compile(r"(?:Α/Α )?.{0,12}\b(?:ΚΕΦΑΛΑΙΟ|ΕΝΟΤΗΤΑΣ?|ΠΕΡΙΕΧΟΜΕΝΟ)\b(?!.*[.:;]$)")
_ROW = re.compile(r"(\d{1,2})\.?(?:\s+(?=[^\W\d])|$)")
_SUBROW = re.compile(r"\d{1,2}\.\d")
_MAX_HEADING_LINES = 3  # between the names of the columns and the first row
_MAX_ROW_LINES = 5
# The columns after the chapter: where the tender describes it and whether it is obligatory.
_NEXT_COLUMN = re.compile(r"\s+(?:§.*|ΠΑΡΑΡΤΗΜΑ\b.*|ΝΑΙ\b.*)$", re.DOTALL)
_NOT_A_CHAPTER = re.compile(r"ΠΑΡΑΡΤΗΜΑΤΑ?\W*$")

_COMPLIANCE_ANNEX = re.compile(r"[^.]*(?:ΠΙΝΑΚ|ΦΥΛΛ)\w+ (?:ΤΕΧΝΙΚΗΣ )?ΣΥΜΜΟΡΦΩΣΗΣ")

# "Because the specifications do not fit in the form of the system, they attach a technical offer."
_FILE_OF_ITS_OWN = re.compile(
    rf"(?:ΕΠΕΙΔΗ|ΚΑΘΩΣ),? ΟΙ ΤΕΧΝΙΚΕΣ ΠΡΟΔΙΑΓΡΑΦΕΣ[^.]{{0,40}} ΔΕΝ .*(?:ΕΠΙΣΥΝΑ|ΥΠΟΒ).*{_OFFER}"
    rf"|{_OFFER} \(ΠΟΥ ΘΑ ΥΠΟΒΛΗΘΕΙ ΩΣ ΕΠΙΣΥΝΑΠΤΟΜΕΝΟ"
    rf"|{_OFFER}[^.]{{0,40}} ΥΠΟΒΑΛΛΟΝΤΑΙ[^.]{{0,60}} ΑΡΧΕΙΟΥ"
)


def offer_annexes(document: Document, after_page: int) -> tuple[tuple[TextLine, ...], ...]:
    """The annexes that set out the technical offer, each from its title to the next title."""
    lines = document.lines
    titles = [n for n, line in enumerate(lines) if _TITLE.match(line.text)]
    return tuple(
        lines[start:end]
        for start, end in pairwise((*titles, len(lines)))
        if lines[start].page > after_page and _CONTENTS_ANNEX.search(fold(lines[start].text))
    )


def compliance_annexes(document: Document, after_page: int) -> tuple[TextLine, ...]:
    """The titles of annexes that are compliance tables, which a bidder fills in for the bid."""
    return tuple(
        line
        for line in document.lines
        if line.page > after_page
        and _TITLE.match(line.text)
        and _COMPLIANCE_ANNEX.match(fold(line.text))
    )


def contents_heading(text: str) -> bool:
    """Whether a passage ends with the heading of the contents, with the chapters after it."""
    return _CONTENTS_HEADING.search(fold(text)) is not None


def contents_rows(lines: tuple[TextLine, ...]) -> tuple[TextLine, ...]:
    """The chapters of the first numbered table of contents, each without its number."""
    for start, line in enumerate(lines):
        if _COLUMNS.match(fold(line.text)):
            for first in range(start + 1, min(start + 2 + _MAX_HEADING_LINES, len(lines))):
                if (found := _ROW.match(lines[first].text)) and found[1] == "1":
                    return _rows(lines[first:])
    return ()


def _rows(lines: tuple[TextLine, ...]) -> tuple[TextLine, ...]:
    rows: list[list[TextLine]] = []
    inside = False
    for line in lines:
        found = _ROW.match(line.text)
        if found and int(found[1]) == len(rows) + 1:
            rows.append([TextLine(line.page, line.text[found.end() :])])
            inside = True
        elif _SUBROW.match(line.text):
            inside = False
        elif inside and len(rows[-1]) < _MAX_ROW_LINES:
            rows[-1].append(line)
    joined = (
        TextLine(row[0].page, " ".join(part.text for part in row if part.text)) for row in rows
    )
    chapters = (TextLine(row.page, _NEXT_COLUMN.sub("", row.text).strip()) for row in joined)
    return tuple(row for row in chapters if row.text and not _NOT_A_CHAPTER.match(fold(row.text)))


def named_chapter(text: str) -> dict[str, str]:
    """A chapter that is one more statement of the bidder, not a paper of a new kind."""
    return {"declaration": "Υπεύθυνη δήλωση"} if fold(text).startswith("ΔΗΛΩΣ") else {}


def file_of_its_own(text: str) -> bool:
    """Whether the technical offer goes in as a file beside the form of the system."""
    return _FILE_OF_ITS_OWN.search(fold(text)) is not None
