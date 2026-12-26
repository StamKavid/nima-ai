"""The bidder's own facts, supplied by the bidder. Nothing here is guessed or looked up."""

import json
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from nima.bids import BidError
from nima.bids.requirements import DOCUMENTS

VERSION = "nima-company-profile-v1"
MAX_BYTES = 1024 * 1024
_KEYS = frozenset(key for key, _, _ in DOCUMENTS)
_ISO = re.compile(r"iso_\d{4,5}")
_DETAILS = (
    "name",
    "tax_id",
    "tax_office",
    "registry_number",
    "address",
    "email",
    "phone",
    "representative",
    "representative_role",
    "description",
)


@dataclass(frozen=True)
class HeldDocument:
    key: str
    title: str
    valid_until: date | None


@dataclass(frozen=True)
class PastContract:
    title: str
    client: str
    year: int
    amount: Decimal | None
    cpv: str | None


@dataclass(frozen=True)
class Company:
    details: dict[str, str]  # only the details the bidder filled in
    documents: tuple[HeldDocument, ...]
    contracts: tuple[PastContract, ...]


def _fields(value: object, required: set[str], optional: set[str]) -> dict[str, object]:
    if not isinstance(value, dict) or not required <= set(value) <= required | optional:
        raise BidError("company_profile")
    return value


def _text(value: object) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 5000:
        raise BidError("company_profile")
    return value.strip()


def _list(value: object) -> list[object]:
    if not isinstance(value, list):
        raise BidError("company_profile")
    return value


def _document(value: object) -> HeldDocument:
    item = _fields(value, {"type", "title"}, {"valid_until"})
    key = _text(item["type"])
    if key not in _KEYS and _ISO.fullmatch(key) is None:
        raise BidError("company_profile")
    until = item.get("valid_until")
    return HeldDocument(
        key, _text(item["title"]), None if until is None else date.fromisoformat(_text(until))
    )


def _contract(value: object) -> PastContract:
    item = _fields(value, {"title", "client", "year"}, {"amount", "cpv"})
    year, amount, cpv = item["year"], item.get("amount"), item.get("cpv")
    if type(year) is not int or not 1950 <= year <= 2100:
        raise BidError("company_profile")
    money = None if amount is None else Decimal(_text(amount))
    if money is not None and (not money.is_finite() or money < 0):
        raise BidError("company_profile")
    return PastContract(
        _text(item["title"]),
        _text(item["client"]),
        year,
        money,
        None if cpv is None else _text(cpv),
    )


def parse_company(raw: bytes) -> Company:
    try:
        root = _fields(json.loads(raw), {"version", "name"}, {*_DETAILS, "documents", "contracts"})
        if root["version"] != VERSION:
            raise BidError("company_profile")
        return Company(
            {key: _text(root[key]) for key in _DETAILS if root.get(key) is not None},
            tuple(_document(item) for item in _list(root.get("documents", []))),
            tuple(_contract(item) for item in _list(root.get("contracts", []))),
        )
    except (ValueError, InvalidOperation, RecursionError):
        # BidError is a ValueError; every cause gets the same fixed reason.
        raise BidError("company_profile") from None


def read_company(path: Path) -> Company:
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    except OSError:
        raise BidError("company_profile") from None
    if len(raw) > MAX_BYTES:
        raise BidError("company_profile")
    return parse_company(raw)
