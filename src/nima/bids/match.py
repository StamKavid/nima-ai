"""Which open tenders fit a bidder's filters, and which documents the bidder already has."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from nima.bids.company import Company
from nima.bids.filed import FILED_KEYS
from nima.bids.items import HELD_KEYS, ITEM_KEYS
from nima.bids.listed import OWN_KEY
from nima.bids.requirements import Reading
from nima.sources.kimdis_notices import Notice

type State = Literal["ready", "expires", "missing", "prepare"]
# A summary (Προκήρυξη) repeats its declaration and has no terms to answer.
SUMMARY = "Προκήρυξη"
# Written afresh for every bid, so never "missing".
PER_BID = (
    frozenset(
        {
            "espd",
            "guarantee",
            "declaration",
            "compliance",
            "technical_offer",
            "samples",
            "manufacturer",
            "certificate",
        }
    )
    | FILED_KEYS
    | (ITEM_KEYS - HELD_KEYS)
)


@dataclass(frozen=True)
class Filters:
    cpvs: tuple[str, ...] = ()
    regions: tuple[str, ...] = ()
    min_budget: Decimal | None = None
    max_budget: Decimal | None = None


@dataclass(frozen=True)
class Check:
    key: str
    state: State
    held: str | None
    valid_until: date | None


def fits(notice: Notice, filters: Filters, now: datetime) -> bool:
    budget = notice.budget_without_vat
    if notice.cancelled or notice.kind == SUMMARY:
        return False
    if notice.deadline is None or notice.deadline <= now:
        return False
    if filters.cpvs and not any(code.startswith(filters.cpvs) for code, _ in notice.cpvs):
        return False
    if filters.regions and not any(code.startswith(filters.regions) for code in notice.regions):
        return False
    if filters.min_budget is not None and (budget is None or budget < filters.min_budget):
        return False
    return not (filters.max_budget is not None and (budget is None or budget > filters.max_budget))


def open_tenders(notices: Iterable[Notice], filters: Filters, now: datetime) -> tuple[Notice, ...]:
    chosen = [notice for notice in notices if fits(notice, filters, now)]
    return tuple(sorted(chosen, key=lambda n: (n.deadline or now, n.reference)))


def check_documents(reading: Reading, company: Company, notice: Notice) -> tuple[Check, ...]:
    """Compare what the tender asks for with what the bidder says it holds."""
    deadline = notice.deadline.date() if notice.deadline else None
    result = []
    for needed in reading.documents:
        if needed.key in PER_BID or needed.key.startswith(OWN_KEY):
            result.append(Check(needed.key, "prepare", None, None))
            continue
        held = [document for document in company.documents if document.key == needed.key]
        if not held:
            result.append(Check(needed.key, "missing", None, None))
            continue
        best = max(held, key=lambda document: document.valid_until or date.max)
        expires = (
            best.valid_until is not None and deadline is not None and best.valid_until < deadline
        )
        state: State = "expires" if expires else "ready"
        result.append(Check(needed.key, state, best.title, best.valid_until))
    return tuple(result)
