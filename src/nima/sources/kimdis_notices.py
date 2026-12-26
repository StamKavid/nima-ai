"""KIMDIS tender notices as reported: what is asked for, by whom, and until when.

Source contract: https://cerpp.eprocurement.gov.gr/khmdhs-opendata/v3/api-docs
"""

import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from nima.sources.base import SourcePageError, SourceRequest

BASE = "https://cerpp.eprocurement.gov.gr/khmdhs-opendata/notice"
REFERENCE = re.compile(r"\d{2}PROC\d{9}")
OPEN_PROCEDURE = "1"
MAX_PAGE_SIZE = 200
ATHENS = ZoneInfo("Europe/Athens")


class InvalidNotice(SourcePageError):
    """A notice or its page cannot be read without guessing."""


@dataclass(frozen=True)
class Line:
    description: str
    quantity: Decimal | None
    unit: str | None
    cost_without_vat: Decimal | None


@dataclass(frozen=True)
class Notice:
    reference: str
    title: str
    kind: str | None
    procedure: str | None
    buyer: str
    deadline: datetime | None
    budget_without_vat: Decimal | None
    cpvs: tuple[tuple[str, str], ...]
    regions: tuple[str, ...]
    cancelled: bool
    lines: tuple[Line, ...]


@dataclass(frozen=True)
class NoticePage:
    notices: tuple[Notice, ...]
    unreadable: int
    last: bool
    total: int


def checked_reference(value: str) -> str:
    if REFERENCE.fullmatch(value) is None or not value.isascii():
        raise ValueError("Use a KIMDIS notice reference such as 26PROC000000001")
    return value


def search_request(
    page: int,
    published: tuple[date, date],
    due_after: datetime,
    budget: tuple[Decimal | None, Decimal | None] = (None, None),
) -> SourceRequest:
    """Ask only for tenders still open, so a search takes few pages."""
    body: dict[str, object] = {
        "dateFrom": published[0].isoformat(),
        "dateTo": published[1].isoformat(),
        "procedureType": OPEN_PROCEDURE,
        # This one field takes minutes and a space, in Greek wall-clock time.
        "finalDateFrom": f"{due_after.astimezone(ATHENS):%Y-%m-%d %H:%M}",
    }
    for name, value in zip(("totalCostFrom", "totalCostTo"), budget, strict=True):
        if value is not None:
            body[name] = float(value)
    return SourceRequest("POST", BASE, {"page": page}, body, "application/json")


def notice_request(reference: str) -> SourceRequest:
    body: dict[str, object] = {"referenceNumber": checked_reference(reference)}
    return SourceRequest("POST", BASE, {"page": 0}, body, "application/json")


def document_request(reference: str) -> SourceRequest:
    url = f"{BASE}/attachment/{checked_reference(reference)}"
    return SourceRequest("GET", url, {}, None, "application/pdf")


def _object(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise InvalidNotice("notice_object")
    return value


def _items(value: object) -> list[object]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise InvalidNotice("notice_list")
    return value


def _text(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise InvalidNotice("notice_text")
    return value.strip() or None


def _required(value: object) -> str:
    text = _text(value)
    if text is None:
        raise InvalidNotice("notice_text")
    return text


def _label(value: object) -> str | None:
    return None if value is None else _text(_object(value).get("value"))


def _number(value: object) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, Decimal)):
        raise InvalidNotice("notice_number")
    number = Decimal(value)
    if not number.is_finite() or number < 0:
        raise InvalidNotice("notice_number")
    return number


def _deadline(value: object) -> datetime | None:
    text = _text(value)
    if text is None:
        return None
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        raise InvalidNotice("notice_deadline") from None
    # The source gives Greek wall-clock time without an offset.
    return parsed.replace(tzinfo=ATHENS) if parsed.tzinfo is None else parsed.astimezone(ATHENS)


def parse_notice(value: object) -> Notice:
    record = _object(value)
    reference = _required(record.get("referenceNumber"))
    if REFERENCE.fullmatch(reference) is None:
        raise InvalidNotice("notice_reference")
    cancelled = record.get("cancelled")
    if not isinstance(cancelled, bool):
        raise InvalidNotice("notice_cancelled")
    lines: list[Line] = []
    cpvs: dict[str, str] = {}
    for item in _items(record.get("objectDetails")):
        detail = _object(item)
        lines.append(
            Line(
                _text(detail.get("shortDescription")) or "",
                _number(detail.get("quantity")),
                _label(detail.get("type")),
                _number(detail.get("costWithoutVAT")),
            )
        )
        for entry in _items(detail.get("cpvs")):
            cpv = _object(entry)
            cpvs.setdefault(_required(cpv.get("key")), _text(cpv.get("value")) or "")
    regions = (_object(entry).get("nutsCode") for entry in _items(record.get("nutsCodes")))
    return Notice(
        reference=reference,
        title=_required(record.get("title")),
        kind=_label(record.get("noticeType")),
        procedure=_label(record.get("typeOfProcedure")),
        buyer=_required(_object(record.get("organization")).get("value")),
        deadline=_deadline(record.get("finalSubmissionDate")),
        budget_without_vat=_number(record.get("totalCostWithoutVAT")),
        cpvs=tuple(cpvs.items()),
        regions=tuple(_required(_object(code).get("key")) for code in regions if code),
        cancelled=cancelled,
        lines=tuple(lines),
    )


def parse_page(raw: bytes) -> NoticePage:
    """Read one page. An unreadable notice is counted, never silently dropped."""
    try:
        page = _object(json.loads(raw, parse_float=Decimal))
    except (ValueError, RecursionError):
        raise InvalidNotice("page_json") from None
    content, last, total = page.get("content"), page.get("last"), page.get("totalElements")
    if (
        not isinstance(content, list)
        or len(content) > MAX_PAGE_SIZE
        or not isinstance(last, bool)
        or type(total) is not int
    ):
        raise InvalidNotice("page_shape")
    notices: list[Notice] = []
    unreadable = 0
    for item in content:
        try:
            notices.append(parse_notice(item))
        except InvalidNotice:
            unreadable += 1
    return NoticePage(tuple(notices), unreadable, last, total)
