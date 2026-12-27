"""When the tender wants a paper: with the bid, although it is described somewhere else.

The standard text lets a bidder declare most things in the ΕΕΕΣ and prove them after winning. Some
buyers change that in the section on proof ("they bring the papers of paragraph 2.2.6 with the
bid"), or list in an annex what bidders submit. Both sentences are easy to miss.
"""

import re

from nima.bids.document import fold

_SENTENCE = re.compile(r"(?<=[^\d\s])[.;·]\s")
_BRINGS = re.compile(r"ΠΡΟΣΚΟΜΙΖ|ΥΠΟΒΑΛΛ|ΠΡΟΣΚΟΜΙΣ|ΥΠΟΒΑΛΟΥΝ")
_WITH_THE_BID = re.compile(r"ΚΑΤΑ ΤΗΝ ΥΠΟΒΟΛΗ ΤΗΣ ΠΡΟΣΦΟΡΑΣ|ΜΑΖΙ ΜΕ ΤΗΝ ΠΡΟΣΦΟΡΑ")
_PARAGRAPH = re.compile(r"ΠΑΡΑΓΡΑΦ\w+ (\d+(?:\.\d+)+)")
# The ΕΕΕΣ is always due with the bid, and it names the same paragraphs as what it stands for.
_OTHER_PAPER = re.compile(r"\bΕΕΕΣ\b|\bΔΕΝ\b|ΑΝΑΔΟΧ")
_BIDDERS_SUBMIT = re.compile(
    r"(?:ΟΙΚΟΝΟΜΙΚΟΙ ΦΟΡΕΙΣ|ΠΡΟΣΦΕΡΟΝΤΕΣ|ΥΠΟΨΗΦΙΟΙ)[^.]{0,60}"
    r"(?:ΥΠΟΒΑΛ|ΠΡΟΣΚΟΜΙ)\w+[^.]{0,40}(?:ΔΙΚΑΙΟΛΟΓΗΤΙΚΑ|ΠΙΣΤΟΠΟΙΗΤΙΚΑ|ΕΓΓΡΑΦΑ)"
)
# "With their bid the bidders have to file:", in either order, and nothing after it but the list.
_BIDDER = r"(?:ΟΙΚΟΝΟΜΙΚΟΙ ΦΟΡΕΙΣ|ΠΡΟΣΦΕΡΟΝΤΕΣ|ΥΠΟΨΗΦΙΟΙ|ΣΥΜΜΕΤΕΧΟΝΤΕΣ|ΔΙΚΑΙΟΥΜΕΝΟΙ ΣΥΜΜΕΤΟΧΗΣ)"
_WITH_THEIR_BID = r"ΜΕ ΤΗΝ (?:ΤΕΧΝΙΚΗ )?ΠΡΟΣΦΟΡΑ"
_FILE = r"(?:ΥΠΟΒΑΛ|ΠΡΟΣΚΟΜΙ|ΚΑΤΑΘΕ)"
_FILED_WITH_BID = re.compile(
    rf"(?:{_WITH_THEIR_BID}[^.]{{0,40}}{_BIDDER}[^.]{{0,80}}{_FILE}"
    rf"|{_BIDDER}[^.]{{0,80}}{_FILE}\w+[^.]{{0,20}}{_WITH_THEIR_BID})[^.]*:$"
)


def paragraphs_due_with_bid(text: str) -> tuple[str, ...]:
    """The numbers of the paragraphs whose papers this passage wants with the bid."""
    return tuple(
        number
        for sentence in _SENTENCE.split(fold(text))
        if _WITH_THE_BID.search(sentence)
        and _BRINGS.search(sentence)
        and not _OTHER_PAPER.search(sentence)
        for number in _PARAGRAPH.findall(sentence)
    )


def lists_bidder_papers(text: str) -> bool:
    """Whether a passage says that bidders submit papers, so the list after it names them."""
    folded = fold(text)
    submits = _BIDDERS_SUBMIT.search(folded) or _FILED_WITH_BID.search(folded)
    return submits is not None and "ΑΝΑΔΟΧΟΣ" not in folded
