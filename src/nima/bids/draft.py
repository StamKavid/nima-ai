"""A first draft of the bid file in Greek, for a person to complete, check and sign.

Every company fact comes from the bidder's profile and every requirement is quoted from the tender.
A fact nobody supplied stays a visible blank; prices are always left blank.
"""

from decimal import Decimal
from html import escape
from importlib.resources import files
from string import Template

from nima.bids.annexes import threatens_exclusion
from nima.bids.company import Company
from nima.bids.document import fold
from nima.bids.fetch import Tender
from nima.bids.items import ITEM_KEYS
from nima.bids.match import Check
from nima.bids.requirements import PAST_WORK, SECTIONS, Quote, Reading, Requirement, documents_in

BLANK = '<mark class="blank">[{}]</mark>'
LABELS = {key: label for key, label, _, _ in SECTIONS}
STAGES = {
    "submit": "Υποβάλλεται με την προσφορά",
    "hold": "Δηλώνεται στο ΕΕΕΣ· δείτε το απόσπασμα για το πότε υποβάλλεται",
    "annex": "Αναφέρεται σε παράρτημα ή σε πρόσκληση· ελέγξτε αν υποβάλλεται με την προσφορά",
    "award": "Ζητείται από τον προσωρινό ανάδοχο",
}
STATES = {
    "ready": "Υπάρχει",
    "expires": "Λήγει πριν από την προθεσμία",
    "missing": "Λείπει",
    "prepare": "Ετοιμάζεται για κάθε προσφορά",
}


def _t(value: object) -> str:
    return escape(str(value), quote=True)


def money(value: Decimal | None) -> str:
    if value is None:
        return "δεν αναφέρεται"
    return f"{value:,.2f}".translate(str.maketrans(",.", ".,")) + " €"


def _quantity(value: Decimal | None) -> str:
    return "" if value is None else f"{value.normalize():f}".replace(".", ",")


def _quote(quote: Quote) -> str:
    return f'<q>{_t(quote.text)}</q> <span class="page">σελ. {quote.page}</span>'


def _fact(company: Company, key: str, blank: str) -> str:
    value = company.details.get(key)
    return BLANK.format(_t(blank)) if value is None else _t(value)


def _facts(tender: Tender, reading: Reading) -> str:
    notice = tender.notice
    if reading.validity is None:
        validity = "δεν βρέθηκε"
    else:
        count, unit = reading.validity
        validity = f"{count} {'μήνες' if unit == 'months' else 'ημέρες'}"
    amounts = ", ".join(money(value) for value, _ in reading.guarantee_amounts)
    amounts = amounts or "δεν βρέθηκε ποσό σε ευρώ"
    if reading.guarantee_table_page is not None:
        amounts += f"<br>Ανά τμήμα: δείτε τον πίνακα στη σελ. {reading.guarantee_table_page}."
    rows = [
        ("Αναθέτουσα αρχή", _t(notice.buyer)),
        ("ΑΔΑΜ", _t(notice.reference)),
        (
            "Προθεσμία υποβολής",
            f"{notice.deadline:%d/%m/%Y %H:%M}" if notice.deadline else "δεν αναφέρεται",
        ),
        ("Προϋπολογισμός χωρίς ΦΠΑ", money(notice.budget_without_vat)),
        ("CPV", "<br>".join(_t(f"{code} {label}") for code, label in notice.cpvs)),
        (
            "Εγγύηση συμμετοχής",
            amounts + (f"<br>{_quote(reading.guarantee_quote)}" if reading.guarantee_quote else ""),
        ),
        (
            "Ισχύς προσφοράς",
            validity + (f"<br>{_quote(reading.validity_quote)}" if reading.validity_quote else ""),
        ),
    ]
    return "".join(f"<tr><th>{name}</th><td>{value}</td></tr>" for name, value in rows)


def _limits(reading: Reading) -> str:
    items = [
        "Από τα παραρτήματα αναζητήθηκαν μόνο σημεία που ζητούν έγγραφα. Οι τεχνικές "
        "προδιαγραφές δεν ελέγχθηκαν. Διαβάστε τα ξεχωριστά.",
        "Η λίστα εγγράφων πιάνει τα συνηθισμένα έγγραφα και μπορεί να της ξεφύγουν άλλα.",
        "Δεν ελέγχθηκε αν υπάρχουν διευκρινίσεις ή τροποποιήσεις μετά τη δημοσίευση.",
    ]
    if reading.not_found:
        names = ", ".join(LABELS[key] for key in reading.not_found)
        items.append(f"Δεν βρέθηκαν στο έγγραφο οι ενότητες: {_t(names)}.")
    if reading.unread_pages:
        pages = ", ".join(map(str, reading.unread_pages))
        items.append(f"Σελίδες χωρίς αναγνώσιμο κείμενο (πιθανόν σαρωμένες ή κενές): {pages}.")
    return "".join(f"<li>{item}</li>" for item in items)


def _checklist(reading: Reading, checks: tuple[Check, ...]) -> str:
    rows = []
    for needed, check in zip(reading.documents, checks, strict=True):
        held = f"<br>{_t(check.held)}" if check.held else ""
        until = f", έως {check.valid_until:%d/%m/%Y}" if check.valid_until else ""
        timing = f"<br>{_quote(needed.timing)}" if needed.timing else ""
        # A person must see every condition that can reject the bid, not only the first mention, and
        # every item of a kind such as "Περιγραφή", because each one is a paper of its own.
        first, *others = needed.quotes
        shown = [
            first,
            *(q for q in others if needed.key in ITEM_KEYS or threatens_exclusion(q.text)),
        ]
        more = len(needed.quotes) - len(shown)
        rows.append(
            f'<tr class="{check.state}"><td>{_t(needed.label)}</td>'
            f"<td>{STAGES[needed.stage]}{timing}</td>"
            f"<td><strong>{STATES[check.state]}</strong>{held}{until}</td>"
            f"<td>{'<br>'.join(_quote(quote) for quote in shown)}"
            + (f" <small>και σε {more} ακόμη σημεία</small>" if more else "")
            + "</td></tr>"
        )
    return "".join(rows)


def _passages(quotes: tuple[Quote, ...], none: str) -> str:
    if not quotes:
        return f"<p>{none}</p>"
    return "<ul>" + "".join(f"<li>{_quote(quote)}</li>" for quote in quotes) + "</ul>"


def _contracts(tender: Tender, company: Company) -> str:
    """Past contracts in the same CPV division first; the rest are the bidder's to drop."""
    divisions = {code[:2] for code, _ in tender.notice.cpvs}
    ordered = sorted(company.contracts, key=lambda c: ((c.cpv or "")[:2] not in divisions, -c.year))
    if not ordered:
        blank = BLANK.format("ΣΥΜΠΛΗΡΩΣΤΕ συναφείς συμβάσεις")
        return f'<tr><td colspan="5">{blank}</td></tr>'
    return "".join(
        f"<tr><td>{_t(c.title)}</td><td>{_t(c.client)}</td><td>{c.year}</td>"
        f"<td>{money(c.amount)}</td>"
        f"<td>{'Ναι' if (c.cpv or '')[:2] in divisions else 'Ελέγξτε'}</td></tr>"
        for c in ordered
    )


def _answer(item: Requirement, checks: dict[str, Check], company: Company) -> str:
    """What the bidder's own profile already says; a person still confirms or writes the rest."""
    known = []
    for key in documents_in(item.quote.text):
        check = checks.get(key)
        if check is None or check.held is None:
            continue
        until = f", ισχύει έως {check.valid_until:%d/%m/%Y}" if check.valid_until else ""
        late = " <strong>Λήγει πριν από την προθεσμία.</strong>" if check.state == "expires" else ""
        known.append(f"Η εταιρεία διαθέτει: {_t(check.held)}{until}.{late}")
    if (
        company.contracts
        and item.section == "technical"
        and PAST_WORK.search(fold(item.quote.text))
    ):
        known.append("Δείτε τον πίνακα «Συναφείς συμβάσεις» και κρατήστε όσες ταιριάζουν.")
    blank = "ΕΛΕΓΞΤΕ ΚΑΙ ΣΥΜΠΛΗΡΩΣΤΕ" if known else "ΑΠΑΝΤΗΣΗ"
    return "<br>".join([*known, BLANK.format(blank)])


def _answers(reading: Reading, company: Company, checks: tuple[Check, ...]) -> str:
    held = {check.key: check for check in checks}
    parts = []
    for key in dict.fromkeys(item.section for item in reading.requirements):
        rows = "".join(
            f"<tr><td>{_quote(item.quote)}"
            + (" <strong>Λόγος απόρριψης ή αποκλεισμού</strong>" if item.exclusion else "")
            + f"</td><td>{_answer(item, held, company)}</td></tr>"
            for item in reading.requirements
            if item.section == key
        )
        parts.append(
            f"<h3>{_t(LABELS[key])}</h3><table class='answers'>"
            "<thead><tr><th>Τι ζητά η διακήρυξη</th>"
            f"<th>Απάντηση</th></tr></thead><tbody>{rows}</tbody></table>"
        )
    none = ", ".join(LABELS[key] for key in reading.nothing_required)
    if none:
        parts.append(f"<p>Η διακήρυξη δεν ζητά κάτι ή αφήνει κενό για: {_t(none)}.</p>")
    return "".join(parts)


def _prices(tender: Tender) -> str:
    blank = BLANK.format("ΤΙΜΗ")
    return "".join(
        f"<tr><td>{number}</td><td>{_t(line.description)}</td><td>{_quantity(line.quantity)}</td>"
        f"<td>{_t(line.unit or '')}</td><td>{money(line.cost_without_vat)}</td>"
        f"<td>{blank}</td></tr>"
        for number, line in enumerate(tender.notice.lines, 1)
    )


def render(tender: Tender, reading: Reading, company: Company, checks: tuple[Check, ...]) -> bytes:
    if reading.validity is None:
        validity = BLANK.format("ΙΣΧΥΣ ΠΡΟΣΦΟΡΑΣ")
    else:
        count, unit = reading.validity
        validity = f"{count} {'μήνες' if unit == 'months' else 'ημέρες'}"
    page = Template((files("nima.bids") / "draft.html").read_text(encoding="utf-8"))
    return page.substitute(
        title=_t(tender.notice.title),
        reference=_t(tender.notice.reference),
        buyer=_t(tender.notice.buyer),
        facts=_facts(tender, reading),
        limits=_limits(reading),
        checklist=_checklist(reading, checks),
        exclusions=_passages(reading.exclusions, "Δεν βρέθηκε τέτοια διατύπωση."),
        annex=_passages(reading.annex, "Δεν βρέθηκαν τέτοια σημεία. Ελέγξτε τα παραρτήματα."),
        name=_fact(company, "name", "ΕΠΩΝΥΜΙΑ"),
        tax_id=_fact(company, "tax_id", "ΑΦΜ"),
        tax_office=_fact(company, "tax_office", "ΔΟΥ"),
        registry_number=_fact(company, "registry_number", "ΑΡΙΘΜΟΣ ΓΕΜΗ"),
        address=_fact(company, "address", "ΔΙΕΥΘΥΝΣΗ"),
        email=_fact(company, "email", "EMAIL"),
        phone=_fact(company, "phone", "ΤΗΛΕΦΩΝΟ"),
        representative=_fact(company, "representative", "ΝΟΜΙΜΟΣ ΕΚΠΡΟΣΩΠΟΣ"),
        role=_fact(company, "representative_role", "ΙΔΙΟΤΗΤΑ"),
        description=_fact(company, "description", "ΠΕΡΙΓΡΑΦΗ ΕΤΑΙΡΕΙΑΣ"),
        validity=validity,
        contracts=_contracts(tender, company),
        answers=_answers(reading, company, checks),
        prices=_prices(tender),
        document_sha256=tender.document_sha256,
        notice_sha256=tender.notice_sha256,
        retrieved_at=_t(tender.retrieved_at[:16].replace("T", " ")),
    ).encode()
