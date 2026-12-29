"""What a tender asks a bidder for, quoted from the document with its page.

The rules read the standard sections of the Greek declaration templates for goods and services and
for works, every threat of exclusion, and the annex paragraphs that ask for a paper. They do not
read drawings or scanned pages; the result says which parts were not found or not read.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from decimal import Decimal
from itertools import takewhile
from typing import Literal

from nima.bids.annexes import annex_blocks, asks_for_paper, declaration_form, threatens_exclusion
from nima.bids.document import Document, TextLine, find_section, fold
from nima.bids.filed import (
    asked_without_sections,
    case_opened_by,
    cases_referred_to,
    demands,
    introduces_filed_list,
    introduces_list,
    invites,
    named_in_demand,
    named_in_list,
    named_with_price,
    paragraph_referred_to,
    without_promise,
)
from nima.bids.items import paper_opening
from nima.bids.listed import OWN_KEY, filed_items, own_label, same_paper, unnamed, wants_unnamed
from nima.bids.offer import (
    compliance_annexes,
    contents_heading,
    contents_rows,
    file_of_its_own,
    named_chapter,
    offer_annexes,
)
from nima.bids.timing import lists_bidder_papers, paragraphs_due_with_bid

# submit: goes in with the bid. hold: declared in the ΕΕΕΣ, shown when asked. annex: asked for in
# an annex, so a person says when. award: winner only.
# list: each item names a paper, so its opening words can say which. demand: one sentence that wants
# a paper filed with the bid. price: what goes in beside the price. row: a chapter of the technical
# offer, without its number. offer: the technical offer as a file of its own.
type Form = Literal["text", "list", "demand", "price", "row", "offer"]
type Stage = Literal["submit", "hold", "annex", "award", "terms"]

_PREFIX = r"(?:ΚΡΙΤΗΡΙΑ ΕΠΙΛΟΓΗΣ\s*[-–]\s*)?"
# key, Greek label, heading pattern on folded text, when its documents are due
_SECTION_RULES: tuple[tuple[str, str, str, Stage], ...] = (
    ("guarantee", "Εγγύηση συμμετοχής", "ΕΓΓΥΗΣΗ ΣΥΜΜΕΤΟΧΗΣ", "terms"),
    (
        "suitability",
        "Καταλληλότητα άσκησης επαγγελματικής δραστηριότητας",
        r"ΚΑΤΑΛΛΗΛ\w+ (?:ΓΙΑ ΤΗΝ )?ΑΣΚΗΣΗ",
        "hold",
    ),
    ("financial", "Οικονομική επάρκεια", r"ΟΙΚΟΝΟΜΙΚΗ ΚΑΙ ΧΡΗΜΑΤΟΟΙΚΟΝΟΜΙΚΗ", "hold"),
    ("technical", "Τεχνική ικανότητα", r"ΤΕΧΝΙΚΗ ΚΑΙ ΕΠΑΓΓΕΛΜΑΤΙΚΗ", "hold"),
    ("quality", "Πρότυπα ποιότητας και περιβάλλοντος", r"ΠΡΟΤΥΠΑ ΔΙΑΣΦΑΛΙΣΗΣ", "hold"),
    (
        "participation",
        "Δικαιολογητικά συμμετοχής",
        r"(?:Ο ΗΛΕΚΤΡΟΝΙΚΟΣ ΥΠΟΦΑ ?ΚΕΛΟΣ\s*«\s*)?ΔΙΚΑΙΟΛΟΓΗΤΙΚΑ ΣΥΜΜΕΤΟΧΗΣ",
        "submit",
    ),
    (
        "technical_offer",
        "Τεχνική προσφορά",
        r"(?:ΠΕΡΙΕΧΟΜΕΝΑ ΦΑΚΕΛΟΥ\s*«?\s*)?ΤΕΧΝΙΚΗ ΠΡΟΣΦΟΡΑ",
        "submit",
    ),
    (
        "financial_offer",
        "Οικονομική προσφορά",
        r"(?:ΠΕΡΙΕΧΟΜΕΝΑ ΦΑΚΕΛΟΥ|Ο ΗΛΕΚΤΡΟΝΙΚΟΣ ΥΠΟΦΑ ?ΚΕΛΟΣ)\s*«?\s*ΟΙΚΟΝΟΜΙΚΗ ΠΡΟΣΦΟΡΑ",
        "terms",
    ),
    ("validity", "Χρόνος ισχύος προσφορών", r"ΧΡΟΝΟΣ ΙΣΧΥΟΣ (?:ΤΩΝ )?ΠΡΟΣΦΟΡΩΝ", "terms"),
    ("proof", "Αποδεικτικά μέσα", r"ΑΠΟΔΕΙΚΤΙΚΑ ΜΕΣΑ", "award"),
)
SECTIONS = tuple(
    (key, label, re.compile(_PREFIX + pattern), stage)
    for key, label, pattern, stage in _SECTION_RULES
)
_AWARD_CRITERIA = re.compile(r"ΚΡΙΤΗΡΙ\w+ ΑΝΑΘΕΣΗΣ")
LISTS = ("participation", "technical_offer")  # sections that list the papers of the bid
# Sections whose every paragraph the bidder answers.
ANSWERED = ("suitability", "financial", "technical", "quality", "technical_offer")

_TERMS = ("participation", "financial_offer", "validity")

# key, Greek label, pattern on folded text
DOCUMENTS: tuple[tuple[str, str, re.Pattern[str]], ...] = tuple(
    (key, label, re.compile(pattern))
    for key, label, pattern in (
        ("espd", "ΕΕΕΣ (ESPD)", r"\bΕΕΕΣ\b|ΕΥΡΩΠΑΙΚΟ ΕΝΙΑΙΟ ΕΓΓΡΑΦΟ"),
        (
            "guarantee",
            "Εγγυητική επιστολή συμμετοχής",
            r"ΕΓΓΥΗΣ\w+ ΣΥΜΜΕΤΟΧΗΣ|ΕΓΓΥΗΤΙΚ\w+ ΕΠΙΣΤΟΛ\w+ ΣΥΜΜΕΤΟΧΗΣ",
        ),
        ("declaration", "Υπεύθυνη δήλωση", r"ΥΠΕΥΘΥΝ\w+ ΔΗΛΩΣ"),
        (
            "compliance",
            "Πίνακες ή φύλλα συμμόρφωσης",
            r"(?:ΠΙΝΑΚ|ΦΥΛΛ)\w+ (?:ΤΕΧΝΙΚΗΣ )?ΣΥΜΜΟΡΦΩΣΗΣ",
        ),
        ("samples", "Δείγματα", r"\bΔΕΙΓΜΑΤ"),
        ("leaflets", "Τεχνικά φυλλάδια", r"ΦΥΛΛΑΔΙ|ΡRΟSΡΕCΤUS"),
        (
            "chamber",
            "Βεβαίωση επιμελητηρίου ή μητρώου",
            r"ΕΠΙΜΕΛΗΤΗΡΙ|ΕΠΑΓΓΕΛΜΑΤΙΚ\w+ (?:Η ΕΜΠΟΡΙΚ\w+ )?ΜΗΤΡΩ",
        ),
        (
            "references",
            "Κατάλογος συναφών συμβάσεων",
            r"ΚΑΤΑΛΟΓ\w+[^.]{0,120}(?:ΣΥΜΒΑΣ|ΕΡΓΩΝ|ΠΑΡΑΔΟΣ|ΠΕΛΑΤ)",
        ),
        ("accounts", "Ισολογισμοί ή οικονομικές καταστάσεις", r"ΙΣΟΛΟΓΙΣΜ|ΟΙΚΟΝΟΜΙΚ\w+ ΚΑΤΑΣΤΑΣ"),
        ("criminal_record", "Απόσπασμα ποινικού μητρώου", r"ΠΟΙΝΙΚ\w+ ΜΗΤΡΩ"),
        (
            "tax_clearance",
            "Φορολογική ενημερότητα",
            r"ΦΟΡΟΛΟΓΙΚ\w+ (?:(?:ΚΑΙ ΑΣΦΑΛΙΣΤΙΚ\w+ )?ΕΝΗΜΕΡΟΤΗΤ|ΥΠΟΧΡΕΩΣ)",
        ),
        (
            "social_clearance",
            "Ασφαλιστική ενημερότητα",
            r"ΑΣΦΑΛΙΣΤΙΚ\w+ (?:ΚΑΙ ΦΟΡΟΛΟΓΙΚ\w+ )?ΕΝΗΜΕΡΟΤΗΤ|ΕΦΚΑ|ΕΙΣΦΟΡ\w+ ΚΟΙΝΩΝΙΚΗΣ",
        ),
        ("company_registry", "Πιστοποιητικά ΓΕΜΗ", r"\bΓ\.?\s?Ε\.?\s?ΜΗ\b"),
        ("identity", "Αντίγραφο ταυτότητας ή διαβατηρίου", r"ΔΕΛΤΙΟΥ? ΤΑΥΤΟΤΗΤΑΣ|ΔΙΑΒΑΤΗΡΙ"),
        ("solvency", "Πιστοποιητικό φερεγγυότητας", r"ΦΕΡΕΓΓΥΟΤΗΤ|ΠΙΣΤΟΠΟΙΗΤΙΚ[^.]{0,200}ΠΤΩΧΕΥΣ"),
        ("haccp", "Πιστοποιητικό HACCP", r"\bΗΑCCΡ\b"),
        ("ce_marking", "Σήμανση ή δήλωση CE", r"\bCΕ\b"),
    )
)
# Too broad for the standard sections, where the exact certificate is named.
ANNEX_DOCUMENTS = (
    (
        "manufacturer",
        "Δήλωση ή βεβαίωση κατασκευαστή",
        re.compile(r"(?:ΔΗΛΩΣ|ΒΕΒΑΙΩΣ)[^.]{0,90}(?:ΚΑΤΑΣΚΕΥΑΣΤ|ΑΝΤΙΠΡΟΣΩΠ)"),
    ),
    ("certificate", "Άλλο πιστοποιητικό", re.compile(r"ΠΙΣΤΟΠΟΙΗΤΙΚ")),
)
_ON_REQUEST = re.compile(
    r"ΕΦΟΣΟΝ [^.]{0,30}(?:ΑΠΑΙΤΗΘ|ΖΗΤΗΘ)|ΕΓΓΡΑΦΗ ΠΡΟΣΚΛΗΣ|ΔΥΝΑΤΑΙ[^.]{0,60}ΝΑ ΖΗΤΗΣ"
)
# "ISO 9001:2015, 14001:2015 και 45001:2018" names three standards; the years are not standards.
_ISO = re.compile(
    r"ΙSΟ\s*(?:/\s*ΙΕC\s*)?(\d{4,5}(?:-\d+)?(?::\d{4})?(?:\s*(?:,|ΚΑΙ)\s*\d{4,5}(?:-\d+)?:\d{4})*)"
)
_OHSAS = re.compile(r"ΟΗSΑS\s*18001")
_STANDARD = re.compile(r"(?<![:\d-])\d{4,5}")
# These always go in with the bid, wherever the text mentions them.
_WITH_BID = frozenset({"espd", "guarantee"})
MAX_LISTED = 8  # list items quoted after a passage that ends with a colon
MAX_AMOUNTS = 4  # more than this in the guarantee section is a table of lots
# The usual shares of the budget a guarantee is set at; the law allows at most 2%.
GUARANTEE_SHARES = (Decimal("0.01"), Decimal("0.02"))
CENT = Decimal("0.01")
_EXCLUSION = re.compile(r"ΠΟΙΝΗ ΑΠΟ(?:ΚΛΕΙΣΜΟΥ|ΡΡΙΨΗΣ)|ΑΠΟΡΡΙΠΤΕΤΑΙ|ΑΠΑΡΑΔΕΚΤ")
_NONE_REQUIRED = re.compile(r"ΔΕΝ (?:ΑΠΑΙΤ|ΖΗΤ|ΠΡΟΒΛΕΠ)\w*")
_REQUIRED = re.compile(r"ΑΠΑΙΤ|ΠΡΕΠΕΙ|ΟΦΕΙΛ|ΥΠΟΒΑΛΛ|ΠΡΟΣΚΟΜΙΖ")
# What the winner files later, and the law on the form of leaflets: neither asks a bidder.
_NOT_FROM_BIDDERS = re.compile(
    r"ΑΝΑΔΟΧΟ[^.]{0,80}ΔΙΚΑΙΟΛΟΓΗΤΙΚ\w+ ΚΑΤΑΚΥΡΩΣΗΣ"
    r"|ΦΥΛΛΑΔΙΑ ΚΑΙ ΑΛΛΑ ΕΝΤΥΠΑ, ΕΤΑΙΡΙΚΑ Η ΜΗ"
)
_LEFT_EMPTY = re.compile(r"\W*ΚΕΝΟ\W*")
_SENTENCE = re.compile(r"[.;·]\s")
_MARKER = re.compile(
    r"(?:[α-ωa-z]{1,4}|\d{1,2})[.)]\s|[•▪●➢✓\-–\u00ad\uf000-\uf0ff]\s*\S|\d{1,2}(?:\.\d{1,2}){1,4}"
)
_BULLET = re.compile(r"[•▪●➢✓\-–\u00ad\uf000-\uf0ff]\s*\S")
_NUMBERED = re.compile(r"(?:[α-ω]{1,3}|\d{1,2})[.)]\s*(?=[^\W\d])")
_EURO = re.compile(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d+(?:,\d{1,2})?)\s*(?:€|ΕΥΡΩ)")
_EURO_AFTER = re.compile(r"\((\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d+,\d{2})\)\s*(?:€|ΕΥΡΩ)")
_EURO_BEFORE = re.compile(r"(?<!\d)(?<!\d )€\s*(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d+(?:,\d{1,2})?)")
_EURO_WORD = re.compile(r"ΕΥΡΩ\s*\((\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?)\)")
_PERCENT_OF = re.compile(r"%\s*[*×Χ]\s*[\d.,]+\s*(?:€|ΕΥΡΩ)")
# A table headed "α/α … Εγγύηση €": the number after the last heading is a row number.
_ROW_NUMBER = re.compile(r"(\bΑ/Α\b.*€)\s*\d{1,2}(?![\d.,])")
_SAMPLES = re.compile(r"\bΔΕΙΓΜΑΤ")
_NUMBERS = "ΕΝΟΣ ΔΥΟ ΤΡΙΩΝ ΤΕΣΣΑΡΩΝ ΠΕΝΤΕ ΕΞΙ ΕΠΤΑ ΟΚΤΩ ΕΝΝΕΑ ΔΕΚΑ ΕΝΤΕΚΑ ΔΩΔΕΚΑ"
_WORDS = {word: number for number, word in enumerate(_NUMBERS.split(), 1)}
_PERIOD = re.compile(rf"(\d{{1,3}}|\b(?:{'|'.join(_WORDS)}))\s*\)?\s*(ΜΗΝ|ΗΜΕΡ)")
PAST_WORK = re.compile(r"(?:ΕΚΤΕΛΕΣ|ΟΛΟΚΛΗΡΩΣ|ΥΛΟΠΟΙΗΣ)\w*[^.]{0,120}(?:ΣΥΜΒΑΣ|ΕΡΓ)")
_STAGES: tuple[Stage, ...] = ("submit", "hold", "award", "annex")


@dataclass(frozen=True)
class Quote:
    page: int
    text: str


@dataclass(frozen=True)
class Requirement:
    section: str
    quote: Quote
    exclusion: bool


@dataclass(frozen=True)
class NeededDocument:
    key: str
    label: str
    stage: Stage
    quotes: tuple[Quote, ...]
    timing: Quote | None = None  # why it goes in with the bid, when that is said elsewhere


@dataclass(frozen=True)
class Asked:
    """Passages that ask for papers at one stage, and the passage that sets it if not they."""

    stage: Stage
    quotes: tuple[Quote, ...]
    timing: Quote | None = None
    form: Form = "text"
    whole: bool = False  # every paper in it is due with the bid, also one that no rule can name


@dataclass(frozen=True)
class Reading:
    pages: int
    unread_pages: tuple[int, ...]
    found: tuple[tuple[str, str, int], ...]  # key, section number, page
    not_found: tuple[str, ...]
    nothing_required: tuple[str, ...]
    requirements: tuple[Requirement, ...]
    documents: tuple[NeededDocument, ...]
    guarantee_amounts: tuple[tuple[Decimal, Quote], ...]
    guarantee_table_page: int | None
    guarantee_quote: Quote | None
    validity: tuple[int, Literal["months", "days"]] | None
    validity_quote: Quote | None
    exclusions: tuple[Quote, ...]  # every passage that threatens exclusion
    annex: tuple[Quote, ...]  # annex passages that ask for a paper


def paragraphs(lines: tuple[TextLine, ...]) -> tuple[Quote, ...]:
    """Join wrapped lines; start again at a list marker or after a finished sentence."""
    result: list[Quote] = []
    for line in lines:
        starts = not result or _MARKER.match(line.text) or result[-1].text.endswith((".", ":", ";"))
        if starts:
            result.append(Quote(line.page, line.text))
        else:
            previous = result[-1]
            result[-1] = Quote(previous.page, f"{previous.text} {line.text}")
    return tuple(result)


def _amounts(text: str) -> tuple[Decimal, ...]:
    # "2% * 225.000 €" states the budget the guarantee is worked out from, not the guarantee.
    folded = _ROW_NUMBER.sub(r"\1", _PERCENT_OF.sub("", fold(text)))
    patterns = (_EURO, _EURO_AFTER, _EURO_BEFORE, _EURO_WORD)
    found = [item for pattern in patterns for item in pattern.findall(folded)]
    values = (Decimal(item.replace(".", "").replace(",", ".")) for item in found)
    return tuple(dict.fromkeys(value for value in values if value > 0))


def documents_in(text: str) -> dict[str, str]:
    """Key and label of every known document a passage asks for."""
    # "Not required" cancels its own sentence, not the one after it.
    sentences = _SENTENCE.split(fold(text))
    asked = ". ".join(
        s for s in sentences if not (_NONE_REQUIRED.search(s) or _NOT_FROM_BIDDERS.search(s))
    )
    found = {key: label for key, label, pattern in DOCUMENTS if pattern.search(asked)}
    if "samples" in found and all(_ON_REQUEST.search(s) for s in sentences if _SAMPLES.search(s)):
        del found["samples"]
    numbers = [n for listed in _ISO.findall(asked) for n in _STANDARD.findall(listed)]
    found |= {f"iso_{n}": f"Πιστοποιητικό ISO {n}" for n in numbers}
    # ISO 45001 replaced OHSAS 18001, so a text that names both takes either.
    if _OHSAS.search(asked) and "iso_45001" not in found:
        found["iso_18001"] = "Πιστοποιητικό OHSAS 18001"
    return found


def _named(text: str, stage: Stage, form: Form) -> dict[str, str]:
    if form == "price":
        return named_with_price(text)
    if form == "offer":
        return {"technical_offer": "Τεχνική προσφορά σε δικό της αρχείο"}
    if form == "row":
        named = _named(f"1. {text}", stage, "list")
        return named or named_chapter(text)
    if form == "demand":
        text = without_promise(text)
    named = documents_in(text)
    if form == "list":
        named |= named_in_list(text)
        return named | paper_opening(text, named)
    if form == "demand":
        named |= named_in_demand(text)
    elif stage != "annex":
        return named
    if "ΠΙΣΤΟΠΟΙ" not in fold(text):
        # A specification names the standard a product follows, which is not a paper to submit.
        named = {key: label for key, label in named.items() if not key.startswith("iso_")}
    extra = {key: label for key, label, pattern in ANNEX_DOCUMENTS if pattern.search(fold(text))}
    if named.keys() - {"declaration"}:
        extra.pop("certificate", None)
    return named | extra


def _documents(asked: tuple[Asked, ...]) -> tuple[NeededDocument, ...]:
    """Each document once, at the earliest stage it is asked for."""
    result: dict[str, NeededDocument] = {}
    for wanted in _STAGES:
        found: dict[str, tuple[str, Quote | None, list[Quote]]] = {}
        # Passages that set their own stage come first, so they need no other passage to show why.
        # A single sentence only backs up what a section or a list already says.
        passages = sorted(asked, key=lambda item: (item.form == "demand", item.timing is not None))
        for item in passages:
            for quote in item.quotes if item.stage == wanted else ():
                for key, label in _named(quote.text, item.stage, item.form).items():
                    found.setdefault(key, (label, item.timing, []))[2].append(quote)
        for key, (label, timing, where) in found.items():
            quotes = tuple(dict.fromkeys(where))
            stage = "submit" if key in _WITH_BID else wanted
            result.setdefault(key, NeededDocument(key, label, stage, quotes, timing))
    return tuple(sorted(result.values(), key=lambda needed: _STAGES.index(needed.stage)))


def _own_quotes(item: Asked) -> tuple[Quote, ...]:
    """Papers of a list or a demand that need an entry in the tender's own words."""

    def names(text: str) -> dict[str, str]:
        return _named(text, item.stage, item.form)

    if not item.whole:
        return ()
    if item.form == "row":
        return tuple(quote for quote in item.quotes if not names(quote.text))
    if item.form == "demand":
        return tuple(q for q in item.quotes if not names(q.text) and wants_unnamed(q.text))
    texts = tuple(quote.text for quote in item.quotes)
    # A list found by the passage before it was introduced there.
    items = filed_items(texts, introduced=item.timing is not None)
    return tuple(item.quotes[found.position] for found in unnamed(items, names))


def _with_own(asked: tuple[Asked, ...]) -> tuple[NeededDocument, ...]:
    """The named documents, then what the tender wants with the bid that no rule could name."""
    own: dict[str, tuple[Quote, Quote | None]] = {}
    rest: list[Asked] = []
    for item in asked:
        quotes = _own_quotes(item)
        for quote in quotes:
            own.setdefault(same_paper(quote.text), (quote, item.timing))
        kept = tuple(quote for quote in item.quotes if quote not in quotes)
        rest.append(replace(item, quotes=kept))
    named = _documents(tuple(rest))
    split = sum(needed.stage == "submit" for needed in named)
    unnamed_papers = tuple(
        NeededDocument(f"{OWN_KEY}{n}", own_label(quote.text), "submit", (quote,), timing)
        for n, (quote, timing) in enumerate(own.values(), 1)
    )
    return named[:split] + unnamed_papers + named[split:]


def _holds_budgets(values: tuple[Decimal, ...]) -> bool:
    """One amount is exactly the guarantee for another, so the other is a budget."""
    guarantees = {(value * share).quantize(CENT) for value in values for share in GUARANTEE_SHARES}
    return any(value.quantize(CENT) in guarantees for value in values)


def _guarantee_amounts(
    quotes: tuple[Quote, ...],
) -> tuple[tuple[tuple[Decimal, Quote], ...], int | None]:
    """The stated amounts; a table of lots also holds budgets, so only its page is kept."""
    found = tuple((value, quote) for quote in quotes for value in _amounts(quote.text))
    if not found:
        # The column heading holds the euro sign, so the amounts below it carry none.
        headed = (quote.page for quote in quotes if _ROW_NUMBER.search(fold(quote.text)))
        return (), next(headed, None)
    per_quote = [(quote, _amounts(quote.text)) for quote in quotes]
    budgets = any(_holds_budgets(values) for _, values in per_quote)
    if len({value for value, _ in found}) <= MAX_AMOUNTS and not budgets:
        return found, None
    stated = tuple((v, q) for q, values in per_quote if len(values) == 1 for v in values)
    if len(stated) == len(found):
        # Each lot has a sentence of its own, so there is no table to point to.
        return found, None
    table = next(q for q, values in per_quote if len(values) > 1)
    return stated[:1], table.page


def _with_list(quotes: tuple[Quote, ...], position: int) -> Quote:
    """A passage that ends with a colon says little without what it introduces."""
    quote = quotes[position]
    if not quote.text.endswith(":"):
        return quote
    following = quotes[position + 1 : position + 1 + MAX_LISTED]
    listed = tuple(takewhile(lambda item: _MARKER.match(item.text), following)) or following[:1]
    return Quote(quote.page, " ".join(item.text for item in (quote, *listed)))


def _annex_quotes(document: Document, after_page: int) -> tuple[Quote, ...]:
    """Papers the annexes ask for; a line repeated for every lot is kept once."""
    kept: dict[str, Quote] = {}
    for block in annex_blocks(document, after_page):
        title = block[0]
        if declaration_form(title.text):
            kept[title.text] = Quote(title.page, title.text)
            continue
        quotes = paragraphs(block)
        for position, quote in enumerate(quotes):
            if asks_for_paper(quote.text):
                kept.setdefault(re.sub(r"\W+", "", quote.text), _with_list(quotes, position))
    return tuple(kept.values())


def _listed(following: tuple[Quote, ...]) -> tuple[Quote, ...]:
    """The items of the list that starts here; one can run on into a paragraph of its own."""
    if not following:
        return ()
    marker = next((m for m in (_BULLET, _NUMBERED) if m.match(following[0].text)), None)
    if marker is None:
        return ()
    items: list[Quote] = []
    for quote, after in zip(following, (*following[1:], None), strict=True):
        if marker.match(quote.text):
            items.append(quote)
        elif after is None or not marker.match(after.text):
            break
    return tuple(items)


def _lists(quotes: tuple[Quote, ...], introduces: Callable[[str], bool]) -> tuple[Asked, ...]:
    """The lists of papers to file with the bid, each after a passage that says so."""
    found = (
        (quote, _listed(quotes[n + 1 :]))
        for n, quote in enumerate(quotes)
        if introduces(quote.text)
    )
    return tuple(Asked("submit", items, quote, "list", True) for quote, items in found if items)


def _filed_with_bid(document: Document, everything: tuple[Quote, ...], after: int) -> list[Asked]:
    """What single sentences and lists outside the standard sections want filed with the bid."""
    sentences = tuple(Quote(q.page, text) for q in everything for text in demands(q.text))
    asked = [
        Asked("submit", sentences, form="demand", whole=True),
        *_lists(everything, introduces_filed_list),
    ]
    if criteria := find_section(document, _AWARD_CRITERIA):
        asked += _lists(paragraphs(criteria.lines), introduces_list)
    if after:
        for block in annex_blocks(document, after):
            asked += _lists(paragraphs(block), lists_bidder_papers)
    return asked


def _technical_offer(document: Document, section: tuple[Quote, ...], after: int) -> list[Asked]:
    """The technical offer itself: its file, its chapters and the compliance tables."""
    files = tuple(quote for quote in section if file_of_its_own(quote.text))
    titles = tuple(Quote(line.page, line.text) for line in compliance_annexes(document, after))
    asked = [Asked("submit", files, form="offer"), Asked("submit", titles)]
    for annex in offer_annexes(document, after):
        rows = tuple(Quote(row.page, row.text) for row in contents_rows(annex))
        asked.append(Asked("submit", rows, form="row", whole=True))
        asked += _lists(paragraphs(annex), contents_heading)
    return asked


def _due_with_bid(proof: tuple[Quote, ...]) -> dict[str, Quote]:
    """Sections whose papers the section on proof wants with the bid, and where it says so."""
    due: dict[str, Quote] = {}
    for quote in proof:
        for number in paragraphs_due_with_bid(quote.text):
            due.setdefault(number, quote)
    return due


def _cases_with_bid(
    listed: tuple[Quote, ...], proof: tuple[Quote, ...], number: str
) -> list[Asked]:
    """Cases of the section on proof that the list of bid papers points to."""
    asked: list[Asked] = []
    for item in listed:
        referred = cases_referred_to(item.text)
        if referred is None or referred[0] != number:
            continue
        case, wanted = None, []
        for quote in proof:
            case = case_opened_by(quote.text) or case
            if case in referred[1]:
                wanted.append(quote)
        asked.append(Asked("submit", tuple(wanted), item))
    return asked


def _nothing_required(quotes: tuple[Quote, ...]) -> bool:
    text = fold(" ".join(quote.text for quote in quotes))
    if _LEFT_EMPTY.fullmatch(text):
        return True
    without, count = _NONE_REQUIRED.subn("", text)
    return count > 0 and _REQUIRED.search(without) is None


def _period(quote: Quote | None) -> tuple[int, Literal["months", "days"]] | None:
    match = _PERIOD.search(fold(quote.text)) if quote else None
    if match is None:
        return None
    count = int(match[1]) if match[1].isdecimal() else _WORDS[match[1]]
    return count, "months" if match[2] == "ΜΗΝ" else "days"


def read_requirements(document: Document) -> Reading:
    found: list[tuple[str, str, int]] = []
    missing: list[str] = []
    empty: list[str] = []
    bodies: dict[str, tuple[Stage, tuple[Quote, ...]]] = {}
    for key, _, pattern, stage in SECTIONS:
        section = find_section(document, pattern)
        if section is None or not section.lines:
            missing.append(key)
            continue
        quotes = paragraphs(section.lines)
        found.append((key, section.number, section.page))
        if key in ANSWERED and _nothing_required(quotes):
            empty.append(key)
        bodies[key] = (stage, quotes)

    def quotes_of(key: str) -> tuple[Quote, ...]:
        return bodies[key][1] if key in bodies else ()

    guarantee = quotes_of("guarantee")
    amounts, table_page = _guarantee_amounts(guarantee)
    period = next(iter(quotes_of("validity")), None)
    everything = paragraphs(document.lines)
    threats = [n for n, quote in enumerate(everything) if threatens_exclusion(quote.text)]
    # An annex can repeat a section heading, so the last of the bidding terms says where they end.
    terms_end = max((page for key, _, page in found if key in _TERMS), default=0)
    annex = _annex_quotes(document, terms_end) if terms_end else ()
    if "participation" in missing:
        # The list of documents was not found, but its own section still asks for the guarantee.
        stated = tuple(quote for quote in guarantee if "guarantee" in documents_in(quote.text))
        bodies["guarantee_terms"] = ("submit", stated[:1])
    bodies["exclusions"] = ("submit", tuple(everything[n] for n in threats))
    bodies["annex"] = ("annex", annex)
    due = _due_with_bid(quotes_of("proof"))
    numbers = {key: number for key, number, _ in found}
    asked = [
        Asked(stage, quotes, form="list" if key in LISTS else "text", whole=key in LISTS)
        for key, (stage, quotes) in bodies.items()
    ]
    asked += [
        Asked("submit", quotes, due[numbers[key]])
        for key, (stage, quotes) in bodies.items()
        if stage == "hold" and numbers[key] in due
    ]
    referred = {paragraph_referred_to(quote.text): quote for quote in quotes_of("participation")}
    asked += [
        Asked("submit", quotes, referred[numbers[key]], "list")
        for key, (stage, quotes) in bodies.items()
        if stage == "hold" and numbers[key] in referred
    ]
    listed = tuple(quote for key in LISTS for quote in quotes_of(key))
    asked += _cases_with_bid(listed, quotes_of("proof"), numbers.get("proof", ""))
    asked.append(Asked("submit", quotes_of("financial_offer"), form="price"))
    invitation = any(line.page == 1 and invites(line.text) for line in document.lines)
    if invitation and all(key in missing for key in LISTS):
        # A short invitation has no standard sections, so a person says when each paper is due.
        short = tuple(quote for quote in everything if asked_without_sections(quote.text))
        asked.append(Asked("annex", short, form="demand"))
    asked += _filed_with_bid(document, everything, terms_end)
    if terms_end:
        asked += _technical_offer(document, quotes_of("technical_offer"), terms_end)
    return Reading(
        pages=document.pages,
        unread_pages=document.unread_pages,
        found=tuple(found),
        not_found=tuple(missing),
        nothing_required=tuple(empty),
        requirements=tuple(
            Requirement(key, quote, _EXCLUSION.search(fold(quote.text)) is not None)
            for key in ANSWERED
            if key not in empty
            for quote in quotes_of(key)
        ),
        documents=_with_own(tuple(asked)),
        # A percentage alone leaves this empty.
        guarantee_amounts=amounts,
        guarantee_table_page=table_page,
        guarantee_quote=next(iter(guarantee), None),
        validity=_period(period),
        validity_quote=period,
        exclusions=tuple(_with_list(everything, n) for n in threats),
        annex=annex,
    )
