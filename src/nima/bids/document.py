"""Text and numbered sections of a tender document, with the page each line came from."""

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

# The library ships no type information.
import pypdfium2 as pdfium  # type: ignore[import-untyped]

from nima.bids import BidError
from nima.bids.letters import reread

MAX_PAGES = 1500
# A page with less text than this is a scan or a drawing that has not been read.
MIN_PAGE_TEXT = 50
TERMS_CHAPTER = 2

_LOOKALIKES = str.maketrans("ABEZHIKMNOPTXY", "ΑΒΕΖΗΙΚΜΝΟΡΤΧΥ")
_HEADING = re.compile(r"\s*(\d{1,2}(?:\.\d{1,2}){1,3})\.?\s*([^\s\d.].*)")
# A PDF can lose the chapter number: ".4.5 Χρόνος ισχύος" for "2.4.5". Only the terms are searched
# by title, so the chapter is taken to be theirs.
_NO_CHAPTER = re.compile(r"^\s*(?=\.\d{1,2}\.\d{1,2}\.?\s)")
# Works declarations number by article and letter: "Άρθρο 15: Εγγύηση", "22.Β. Καταλληλότητα".
_ARTICLE = re.compile(r"\s*ΑΡΘΡΟ\s+(\d{1,2})\s*[:.–-]?\s*([^\s\d.:].*)")
_LETTERED = re.compile(r"\s*(\d{1,2})\.\s?(ΣΤ|[Α-Ε])((?:\.\d{1,2})*)\.?\s+(\S.*)")
_LETTERS = {"Α": 1, "Β": 2, "Γ": 3, "Δ": 4, "Ε": 5, "ΣΤ": 6}
_LEADER = re.compile(r"\.{4,}|…{2,}")
# PDFium marks a hyphen at the end of a line with U+0002, and some files put tabs between words.
_CONTROLS = str.maketrans({"\x00": "", "\x02": "-", "\t": " "})
_WORDS = re.compile(r"[^\W\d_]+")
_SPACED = re.compile(r"[^\W\d_]+(?: [^\W\d_]+)+")
# A final sigma is never a word, so a page full of loose ones has spaces inside its words.
_LOOSE_SIGMA = re.compile(r"(?<!\S)ς(?!\w)")
MIN_LOOSE_SIGMAS = 20
# Two of these side by side are two words, even if the text also runs them together somewhere.
_SHORT_WORDS = frozenset(
    {
        "Η",
        "Ο",
        "ΟΙ",
        "ΤΟ",
        "ΤΑ",
        "ΤΗ",
        "ΤΗΝ",
        "ΤΗΣ",
        "ΤΟΝ",
        "ΤΟΥ",
        "ΤΟΥΣ",
        "ΤΩΝ",
        "ΤΙΣ",
        "ΜΕ",
        "ΣΕ",
        "ΝΑ",
        "ΘΑ",
        "ΩΣ",
        "ΚΑΙ",
        "ΓΙΑ",
        "ΑΠΟ",
        "ΚΑΤΑ",
        "ΔΕΝ",
        "ΠΟΥ",
        "ΟΤΙ",
    }
)
MAX_PIECES = 4
MIN_JOINED = 4
# Some old Greek fonts are stored as other letters, which leaves final sigmas inside words.
_INNER_SIGMA = re.compile(r"ς(?=[^\W\d_])")
MAX_INNER_SIGMA_SHARE = 0.05  # of all words


def fold(text: str) -> str:
    """Upper case without accents and with Latin lookalikes made Greek; same length as the input."""
    plain = "".join((unicodedata.normalize("NFD", c)[0].upper() or c)[0] for c in text)
    return plain.translate(_LOOKALIKES)


@dataclass(frozen=True)
class TextLine:
    page: int
    text: str


@dataclass(frozen=True)
class Document:
    pages: int
    unread_pages: tuple[int, ...]
    lines: tuple[TextLine, ...]


@dataclass(frozen=True)
class Section:
    number: str
    title: str
    page: int
    lines: tuple[TextLine, ...]


def rejoin(texts: list[str]) -> list[str]:
    """Close spaces inside words, when the document has them, using its own unbroken words."""
    if sum(len(_LOOSE_SIGMA.findall(text)) for text in texts) < MIN_LOOSE_SIGMAS:
        return texts
    known = {fold(word) for text in texts for word in _WORDS.findall(text)}

    def joined(match: re.Match[str]) -> str:
        pieces, result = match[0].split(" "), []
        while pieces:
            for size in range(min(MAX_PIECES, len(pieces)), 1, -1):
                word = "".join(pieces[:size])
                if _SHORT_WORDS.issuperset(map(fold, pieces[:size])):
                    continue
                if (len(word) >= MIN_JOINED and fold(word) in known) or (
                    size == 2 and pieces[1] == "ς"
                ):
                    break
            else:
                size, word = 1, pieces[0]
            result.append(word)
            pieces = pieces[size:]
        return " ".join(result)

    return [_SPACED.sub(joined, text) for text in texts]


def _wrong_letters(texts: list[str]) -> bool:
    words = sum(len(_WORDS.findall(text)) for text in texts)
    inner = sum(len(_INNER_SIGMA.findall(text)) for text in texts)
    return inner > words * MAX_INNER_SIGMA_SHARE


def from_pages(texts: list[str]) -> Document:
    """Drop headers and footers: lines that repeat, page numbers aside, on most pages."""
    split = [[line.strip() for line in text.splitlines() if line.strip()] for text in texts]
    shapes = Counter(s for page in split for s in {re.sub(r"\d+", "#", line) for line in page})
    common = {shape for shape, count in shapes.items() if count > max(2, len(texts) // 2)}
    lines = tuple(
        TextLine(number, line)
        for number, page in enumerate(split, 1)
        for line in page
        if re.sub(r"\d+", "#", line) not in common
    )
    unread = tuple(n for n, text in enumerate(texts, 1) if len(text.strip()) < MIN_PAGE_TEXT)
    return Document(len(texts), unread, lines)


def read_pdf(body: bytes) -> Document:
    try:
        document = pdfium.PdfDocument(body)
        try:
            if not 1 <= len(document) <= MAX_PAGES:
                raise BidError("document_pages")
            texts = [page.get_textpage().get_text_bounded() for page in document]
            if _wrong_letters(texts):
                texts = reread(document)
        finally:
            document.close()
    except pdfium.PdfiumError:
        raise BidError("document_unreadable") from None
    texts = [text.translate(_CONTROLS) for text in texts]
    if _wrong_letters(texts):
        raise BidError("document_letters")
    return from_pages(rejoin(texts))


def _heading(text: str) -> tuple[tuple[int, ...], str] | None:
    if _LEADER.search(text):
        return None
    text = _NO_CHAPTER.sub(str(TERMS_CHAPTER), text)
    folded = fold(text)
    if match := _HEADING.fullmatch(text):
        number, start = tuple(int(part) for part in match[1].split(".")), match.start(2)
    elif match := _ARTICLE.fullmatch(folded):
        number, start = (int(match[1]),), match.start(2)
    elif match := _LETTERED.fullmatch(folded):
        rest = (int(part) for part in match[3].split(".") if part)
        number, start = (int(match[1]), _LETTERS[match[2]], *rest), match.start(4)
    else:
        return None
    title = text[start:].strip()
    # "2.2.3 της παρούσας" is a reference inside a sentence, not a heading.
    if not (title[0].isupper() or title[0] == "«"):
        return None
    return number, title


def find_section(document: Document, title: re.Pattern[str]) -> Section | None:
    """The section whose heading matches, wherever a buyer numbered it.

    Contents entries are skipped. Chapter 2 holds the bidding terms in the standard template, so a
    match there wins over an appendix; then the longest wins, which skips a bare contents entry.
    """
    best: Section | None = None
    best_rank = (False, -1)
    for start, line in enumerate(document.lines):
        head = _heading(line.text)
        if head is None or title.match(fold(head[1])) is None:
            continue
        if any(_LEADER.search(near.text) for near in document.lines[start + 1 : start + 3]):
            continue
        end = start + 1
        while end < len(document.lines):
            following = _heading(document.lines[end].text)
            if (
                following is not None
                and following[0] > head[0]
                and following[0][: len(head[0])] != head[0]
            ):
                break
            end += 1
        body = document.lines[start + 1 : end]
        rank = (head[0][0] == TERMS_CHAPTER, len(body))
        if rank > best_rank:
            best_rank = rank
            best = Section(".".join(map(str, head[0])), head[1], line.page, body)
    return best
