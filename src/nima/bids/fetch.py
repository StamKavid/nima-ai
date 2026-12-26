"""Bounded, archived KIMDIS requests for tender notices and their documents."""

from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import httpx

from nima.bids import BidError
from nima.ingestion.archive import Archive, ArchiveError
from nima.ingestion.transport import (
    Clock,
    CollectionStopped,
    Exchange,
    SystemClock,
    TransportFailed,
)
from nima.sources.base import SourcePageError, SourceRequest
from nima.sources.kimdis import DOCUMENTATION_URL, LICENSE
from nima.sources.kimdis_notices import (
    Notice,
    NoticePage,
    document_request,
    notice_request,
    parse_page,
    search_request,
)

MAX_PAGES = 60
MAX_ATTEMPTS = 4
# KIMDIS answers 502 now and then. A refusal such as 403 or 429 is never retried.
TEMPORARY = frozenset({502, 503, 504})


@dataclass(frozen=True)
class BidLimits:
    max_bytes: int = 64 * 1024 * 1024
    # KIMDIS documents 350 a minute but refused the twelfth page in a row at 40.
    requests_per_minute: float = 20
    request_timeout: float = 60
    run_timeout: float = 300


@dataclass(frozen=True)
class Search:
    notices: tuple[Notice, ...]
    unreadable: int
    complete: bool
    total: int


@dataclass(frozen=True)
class Tender:
    notice: Notice
    document: bytes
    notice_sha256: str
    document_sha256: str
    retrieved_at: str


class Source:
    """One run: every answer is archived before it is read, and the run is recorded."""

    def __init__(
        self,
        client: httpx.Client,
        archive_dir: Path,
        *,
        limits: BidLimits | None = None,
        clock: Clock | None = None,
    ) -> None:
        limits = limits or BidLimits()
        try:
            self._archive = Archive(archive_dir)
            self._receipts: list[dict[str, object]] = []
            self._manifest: dict[str, object] = {
                "format_version": 1,
                "kind": "kimdis-notices",
                "source": DOCUMENTATION_URL,
                "license": LICENSE,
                "limits": asdict(limits),
                "started_at": datetime.now(UTC).isoformat(),
                "attempts": self._receipts,
            }
            self._run = self._archive.start_run(self._manifest)
        except (ArchiveError, OSError):
            raise BidError("archive") from None
        self._exchange = Exchange(client, self._archive, limits, clock or SystemClock())

    def _get(self, request: SourceRequest) -> tuple[bytes, str]:
        try:
            for attempt in range(1, MAX_ATTEMPTS + 1):
                self._exchange.pace()
                receipt: dict[str, object] = {
                    "url": request.url,
                    "params": dict(request.params),
                    "query": None if request.json is None else dict(request.json),
                    "attempt": attempt,
                    "observed_at": datetime.now(UTC).isoformat(),
                    "body_complete": False,
                }
                self._receipts.append(receipt)
                self._archive.write_manifest(self._run, self._manifest)
                try:
                    answer = self._exchange.send(request, receipt)
                except TransportFailed as error:
                    receipt["failure"] = error.kind
                    if attempt == MAX_ATTEMPTS:
                        raise
                else:
                    if answer.status == 200:
                        return answer.body, str(receipt["sha256"])
                    if answer.status == 429:
                        raise BidError("source_rate_limit")
                    if answer.status not in TEMPORARY or attempt == MAX_ATTEMPTS:
                        raise BidError("source_status")
                finally:
                    self._archive.write_manifest(self._run, self._manifest)
                self._exchange.wait(2.0**attempt)
        except CollectionStopped:
            raise BidError("source_transport") from None
        except (ArchiveError, OSError):
            raise BidError("archive") from None
        raise BidError("source_status")  # pragma: no cover - the last attempt always decides

    def _page(self, request: SourceRequest) -> tuple[NoticePage, str]:
        body, digest = self._get(request)
        try:
            return parse_page(body), digest
        except SourcePageError:
            raise BidError("source_response") from None

    def search(
        self,
        published: tuple[date, date],
        due_after: datetime,
        budget: tuple[Decimal | None, Decimal | None] = (None, None),
        *,
        max_pages: int = MAX_PAGES,
    ) -> Search:
        if published[0] > published[1] or not 1 <= max_pages <= MAX_PAGES:
            raise BidError("input")
        found: dict[str, Notice] = {}
        unreadable = total = 0
        for number in range(max_pages):
            page, _ = self._page(search_request(number, published, due_after, budget))
            found.update((notice.reference, notice) for notice in page.notices)
            unreadable, total = unreadable + page.unreadable, page.total
            if page.last:
                return Search(tuple(found.values()), unreadable, True, total)
        return Search(tuple(found.values()), unreadable, False, total)

    def tender(self, reference: str) -> Tender:
        page, notice_digest = self._page(notice_request(reference))
        match = [notice for notice in page.notices if notice.reference == reference]
        if len(match) != 1:
            raise BidError("notice_not_found")
        document, digest = self._get(document_request(reference))
        if not document.startswith(b"%PDF-"):
            raise BidError("document_format")
        return Tender(match[0], document, notice_digest, digest, datetime.now(UTC).isoformat())
