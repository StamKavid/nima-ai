"""Papers that no named rule knows, each kept in the tender's own words.

Buyers add papers nobody can list in advance: a laboratory test, a maker's guarantee, a sample of
one product. When the passage before a list says that its items go in with the bid, each item is a
paper whatever it is called, so the item itself is the entry. The same holds for a sentence that
wants something filed with the bid.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass

from nima.bids.document import fold

_BULLET = re.compile(r"[•▪●➢✓\-–\u00ad\uf000-\uf0ff]\s*(?=\S)")
_NUMBER = re.compile(r"\(?\d{1,2}[.)]\s*(?=[^\d\s])")
# Not the end of a citation that wrapped, such as "ν. 4412/2016" or "παρ. 9".
_LETTER = re.compile(r"\(?(?!Ν\.|ΠΑΡ\.|ΑΡ\.)[Α-Ω]{1,3}[.)]\s*(?=[^\d\s])")
_LEVELS = (_BULLET, _NUMBER, _LETTER)
# "The envelope contains", "they bring", "the following papers are filed".
_FILES = re.compile(
    r"ΠΡΟΣΚΟΜΙ[ΖΣ]|ΥΠΟΒ[ΑΟ]Λ|ΥΠΟΒΛΗΘ|ΚΑΤΑΘΕ|ΚΑΤΑΤΕΘ|ΕΠΙΣΥΝΑ|ΠΑΡΑΔΩΣ|ΠΕΡΙΛΑΜΒΑΝ|ΠΕΡΙΕΧ"
    r"|ΒΑΣΕΙ ΤΩΝ ΟΠΟΙΩΝ ΘΑ ΑΞΙΟΛΟΓΗΘΕΙ"
)
# What they state, how a form is filled in, why a bid is rejected, who is in the team.
_OTHER_LIST = re.compile(
    r"ΑΝΑΦΕΡΟΥΝ|ΣΥΝΤΑΣΣΕΤΑΙ|ΔΗΛΩΝ|ΔΗΛΩΣΗ|ΑΠΟΡΡΙΠΤΕΤΑΙ|ΑΝΑΔΟΧΟΣ|ΟΜΑΔΑ\w* ΕΡΓΟΥ|\bΔΕΝ\b"
    r"|\bΟΤΙ:|ΣΥΜΠΛΗΡΩΝΟΝΤΑΣ"
)
# Statements inside a declaration, and what the template says in every tender.
_NOT_A_PAPER = re.compile(
    r"(?:ΟΤΙ|ΝΑ|ΘΑ|ΔΕΝ|ΕΑΝ|ΑΝ|ΕΦΟΣΟΝ|ΜΕ|ΣΕ|ΣΤΟ[ΝΥ]?Σ?|ΣΤΗ[ΝΣ]?|ΣΤΙΣ|ΣΥΜΦΩΝΑ"
    r"|ΓΙΑ|ΑΠΟ|ΟΠΟΥ|ΟΠΩΣ|ΟΙ ΟΙΚΟΝΟΜΙΚΟΙ)\b"
    r"|\w+(?:ΟΝΤΑΣ|ΩΝΤΑΣ|ΕΤΑΙ|ΟΥΝΤΑΙ|ΟΝΤΑΙ)\b"
    r"|.*(?:ΥΠΕΡΓΟΛΑΒ|ΚΟΙΝΟΠΡΑΞ|\bΕΕΕΣ\b|ΥΠΕΥΘΥΝ\w+ ΔΗΛΩΣ|ΕΓΓΥΗΣ\w+ ΣΥΜΜΕΤΟΧΗΣ"
    r"|ΟΠΟΙΟΔΗΠΟΤΕ ΕΠΙΠΛΕΟΝ|ΠΑΡΑΓΕΤΑΙ|ΠΑΡΑΓΟΜΕΝΟ|ΦΑΚΕΛΟ"
    r"|(?:ΑΝΑΦΕΡΟΝΤΑΙ|ΕΜΠΙΠΤΟΥΝ|ΠΕΡΙΠΤΩΣΕΩΝ|ΠΕΔΙΟΥ).{0,60}ΠΑΡΑΓΡΑΦΟΥ? "
    r"|ΘΑ ΠΡΕΠΕΙ ΝΑ ΠΕΡΙΛΑΜΒΑΝ|ΕΙΝΑΙ ΑΛΗΘ|ΠΡΟΜΗΘΕΥΤΗΣ|ΘΑ ΓΙΝΕΙ)"
    r"|Η ΤΕΧΝΙΚΗ ΠΡΟΣΦΟΡΑ|.{0,20}:$"
)
# The template's own sentences on the ΕΕΕΣ, the envelopes and the file of the system, and those that
# point to a paper another sentence describes.
_TEMPLATE = re.compile(
    r"ΑΚΟΛΟΥΘ|:$|Ε\.Ε\.Ε\.Σ|ΑΝΩΤΕΡΩ|ΣΕ ΙΣΧΥ ΚΑΤΑ|ΩΣ ΔΙΚΑΙΟΛΟΓΗΤΙΚΟ ΣΥΜΜΕΤΟΧΗΣ"
    r"|\bΑΡΧΕΙ[ΟΑ]\b|ΕΝΗΜΕΡΩΣΗ|\bΜΗ (?:ΠΡΟΣΚΟΜ|ΥΠΟΒΟΛ)"
    r"|ΑΝΑΦΕΡΟΝΤΑΙ ΣΤΗΝ ΠΑΡΑΓΡΑΦΟ|ΣΥΛΛΟΓΙΚ\w+ ΣΥΜΒΑΣ"
)
OWN_KEY = "own_"  # then a number: the entry has no kind of its own
_MAX_LABEL = 90
# Only the end of a passage introduces the list after it.
_ENDING = 250
_LAST_WORDS = 120


@dataclass(frozen=True)
class Item:
    position: int  # in the passages that were read
    text: str  # without its number


def _level(folded: str) -> tuple[int, int] | None:
    for level, pattern in enumerate(_LEVELS):
        if match := pattern.match(folded):
            return level, match.end()
    return None


def files_papers(text: str) -> bool:
    folded = fold(text)
    return (
        _FILES.search(folded[-_ENDING:]) is not None
        and _OTHER_LIST.search(folded[-_LAST_WORDS:]) is None
    )


def filed_items(texts: tuple[str, ...], introduced: bool = False) -> tuple[Item, ...]:
    """The items of every list that follows a passage saying the list is filed with the bid."""
    items: list[Item] = []
    level: int | None = None
    for position, text in enumerate(texts):
        folded = fold(text)
        found = _level(folded)
        if found is None:
            listed = position + 1 < len(texts) and _level(fold(texts[position + 1])) is not None
            if text.endswith(":") or level is None:
                introduced, level = files_papers(text), None
            elif not listed:
                # One paragraph can belong to the item above it; two are the text after the list.
                introduced = False
            continue
        if introduced:
            level = found[0] if level is None else level
            # Deeper items say what the paper above them holds.
            if found[0] == level and not _NOT_A_PAPER.match(folded[found[1] :]):
                items.append(Item(position, text[found[1] :]))
        if text.endswith(":") and files_papers(text):
            introduced, level = True, None
    return tuple(items)


def unnamed(items: tuple[Item, ...], names: Callable[[str], dict[str, str]]) -> tuple[Item, ...]:
    """Items that no rule names, and later ones whose every name an earlier item already has."""
    seen: set[str] = set()
    result = []
    for item in items:
        named = names("1. " + item.text).keys()
        if named <= seen:
            result.append(item)
        seen |= named
    return tuple(result)


def wants_unnamed(sentence: str) -> bool:
    """Whether a demand that no rule could name still wants a paper, not only the template's own."""
    # A piece that starts in lower case has lost the words that say which paper it is.
    start = re.match(r"\W*(?:\w{1,2}[.)]\s*)?", sentence)
    whole = start is not None and sentence[start.end() :][:1].isupper()
    return whole and _TEMPLATE.search(fold(sentence).rstrip()) is None


def same_paper(text: str) -> str:
    """Equal for two passages that open alike: a tender repeats its demands in the annexes."""
    return re.sub(r"\W+", "", fold(text))[:_MAX_LABEL]


def own_label(text: str) -> str:
    """The opening words of an item, as the name of its entry."""
    found = _level(fold(text))
    words = text[found[1] :] if found else text
    if len(words) <= _MAX_LABEL:
        return words.rstrip(" .;,")
    return words[:_MAX_LABEL].rsplit(" ", 1)[0].rstrip(" .;,") + "…"
