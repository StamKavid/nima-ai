"""Find open tenders and draft a bid file; stdout is one JSON result, never source text on error."""

import argparse
import json
import os
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Never

from nima.bids import BidError
from nima.bids.company import read_company
from nima.bids.document import read_pdf
from nima.bids.draft import render
from nima.bids.fetch import Source
from nima.bids.match import Filters, check_documents, open_tenders
from nima.bids.requirements import read_requirements
from nima.ingestion.route import RouteError, source_client
from nima.sources.kimdis_notices import ATHENS, Notice, checked_reference

MAX_DAYS = 60


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> Never:
        raise BidError("input")


def _amount(text: str) -> Decimal:
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise BidError("input") from None
    if not value.is_finite() or value < 0:
        raise BidError("input")
    return value


def _days(text: str) -> int:
    if not text.isascii() or not text.isdecimal() or not 1 <= int(text) <= MAX_DAYS:
        raise BidError("input")
    return int(text)


def _parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="python -m nima bids", allow_abbrev=False)
    commands = parser.add_subparsers(dest="operation", required=True, parser_class=_Parser)
    find = commands.add_parser("find", help="List open tenders that fit the filters")
    find.add_argument("--published-within", type=_days, default=14, metavar="DAYS")
    find.add_argument("--cpv", action="append", default=[], help="CPV code or its first digits")
    find.add_argument("--region", action="append", default=[], help="NUTS code such as EL52")
    find.add_argument("--min-budget", type=_amount)
    find.add_argument("--max-budget", type=_amount)
    draft = commands.add_parser("draft", help="Read one tender and draft the bid file")
    draft.add_argument("reference", help="KIMDIS notice reference, for example 26PROC000000001")
    draft.add_argument("--company", type=Path, required=True, help="Private company profile")
    draft.add_argument("--output", type=Path, required=True, help="New HTML file")
    for command in (find, draft):
        command.add_argument("--archive-dir", type=Path, default=Path("data/bids"))
    return parser


def _summary(notice: Notice) -> dict[str, object]:
    budget = notice.budget_without_vat
    return {
        "reference": notice.reference,
        "title": notice.title,
        "buyer": notice.buyer,
        "deadline": notice.deadline.isoformat() if notice.deadline else None,
        "budget_without_vat": None if budget is None else str(budget),
        "cpvs": [code for code, _ in notice.cpvs],
        "regions": list(notice.regions),
    }


def _find(args: argparse.Namespace, now: datetime) -> dict[str, object]:
    filters = Filters(tuple(args.cpv), tuple(args.region), args.min_budget, args.max_budget)
    today: date = now.date()
    with source_client() as client:
        search = Source(client, args.archive_dir).search(
            (today - timedelta(days=args.published_within), today),
            now,
            (args.min_budget, args.max_budget),
        )
    chosen = open_tenders(search.notices, filters, now)
    return {
        "status": "completed" if search.complete else "partial",
        "published_notices": search.total,
        "unreadable_notices": search.unreadable,
        "matching": len(chosen),
        "tenders": [_summary(notice) for notice in chosen],
    }


def _save(path: Path, body: bytes) -> None:
    """Private and new: an edited draft is never overwritten."""
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(body)
    except OSError:
        raise BidError("output") from None


def _draft(args: argparse.Namespace) -> dict[str, object]:
    try:
        reference = checked_reference(args.reference)
    except ValueError:
        raise BidError("input") from None
    company = read_company(args.company)
    if args.output.exists():
        raise BidError("output")
    with source_client() as client:
        tender = Source(client, args.archive_dir).tender(reference)
    reading = read_requirements(read_pdf(tender.document))
    if not reading.found:
        # An invitation in free form or a scan: an empty checklist would look like "nothing needed".
        raise BidError("terms_not_found")
    checks = check_documents(reading, company, tender.notice)
    _save(args.output, render(tender, reading, company, checks))
    return {
        "status": "drafted",
        "reference": reference,
        "pages": reading.pages,
        "unread_pages": len(reading.unread_pages),
        "sections_not_found": list(reading.not_found),
        "requirements": len(reading.requirements),
        "documents": {check.key: check.state for check in checks},
    }


def run(argv: list[str], *, now: datetime | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
        current = now or datetime.now(ATHENS)
        result = _find(args, current) if args.operation == "find" else _draft(args)
    except (BidError, RouteError) as error:
        print(json.dumps({"status": "failed", "failure": error.reason}))
        return 2 if error.reason in {"input", "company_profile", "source_route_required"} else 1
    except KeyboardInterrupt:
        print(json.dumps({"status": "failed", "failure": "interrupted"}))
        return 130
    except SystemExit as error:
        return 0 if error.code == 0 else 2
    print(json.dumps(result, ensure_ascii=False))
    return 0
