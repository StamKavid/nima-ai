"""One bounded HTTP exchange for every source, and paged attempts built on it."""

import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Protocol

import httpx

from nima.ingestion.archive import Archive, ArchiveError
from nima.ingestion.config import Limits
from nima.sources.base import SourceRequest

# Every request to every source carries this one name.
USER_AGENT = "Nima/0.0.1 (public-source evidence collector)"
_RECORDED_HEADERS = {"content-type", "date", "etag", "last-modified", "retry-after"}


class Clock(Protocol):
    def monotonic(self) -> float: ...
    def sleep(self, seconds: float) -> None: ...


class AttemptJournal(Protocol):
    def started(self, receipt: dict[str, object]) -> None: ...
    def finished(self, receipt: dict[str, object]) -> None: ...


class SystemClock:
    monotonic = staticmethod(time.monotonic)
    sleep = staticmethod(time.sleep)


class CollectionStopped(ValueError):
    """A sanitized failure code, without source records or credential text."""


def retry_delay(header: str | None, attempt: int) -> float:
    if header is not None:
        if header.isascii() and header.isdecimal():
            # Avoid unbounded integer parsing from an untrusted header.
            return float(header) if len(header) < 12 else float("inf")
        try:
            instant = parsedate_to_datetime(header)
            if instant.tzinfo is not None:
                return max(0.0, (instant - datetime.now(UTC)).total_seconds())
        except (ValueError, TypeError, OverflowError):
            pass
    return float(2 ** min(attempt - 1, 10))


class TransportFailed(CollectionStopped):
    """No usable response; ``kind`` names the client error without its text or request."""

    def __init__(self, kind: str) -> None:
        self.kind = kind
        super().__init__("transport")


class Budget(Protocol):
    @property
    def max_bytes(self) -> int: ...
    @property
    def requests_per_minute(self) -> float: ...
    @property
    def request_timeout(self) -> float: ...
    @property
    def run_timeout(self) -> float: ...


@dataclass(frozen=True)
class Answer:
    body: bytes = field(repr=False)
    status: int
    retry_after: str | None
    media_type: str


class Exchange:
    """The only way a run reaches a source: paced, bounded, unredirected and archived first.

    Callers own their receipts, retries and meaning of a status; this owns one attempt.
    """

    def __init__(self, client: httpx.Client, archive: Archive, budget: Budget, clock: Clock):
        self._client, self._archive, self._budget, self._clock = client, archive, budget, clock
        self._deadline = clock.monotonic() + budget.run_timeout
        self._previous: float | None = None

    def remaining(self) -> float:
        remaining = self._deadline - self._clock.monotonic()
        if remaining <= 0:
            raise CollectionStopped("time_budget")
        return remaining

    def wait(self, seconds: float) -> None:
        if seconds >= self.remaining():
            raise CollectionStopped("time_budget")
        if seconds > 0:
            self._clock.sleep(seconds)

    def pace(self) -> None:
        """Wait for this run's next permitted request; call before recording an attempt."""
        if self._previous is not None:
            elapsed = self._clock.monotonic() - self._previous
            self.wait(max(0.0, 60 / self._budget.requests_per_minute - elapsed))
        self.remaining()

    def send(
        self,
        request: SourceRequest,
        receipt: dict[str, object],
        *,
        credentials: Mapping[str, str] | None = None,
        record_headers: bool = False,
    ) -> Answer:
        """Send once and fill the receipt as facts arrive.

        Credentials stay out of ``SourceRequest``, receipts and raised errors.
        """
        try:
            timeout = min(self._budget.request_timeout, self.remaining())
            self._previous = self._clock.monotonic()
            with self._client.stream(
                request.method,
                request.url,
                params=dict(request.params),
                json=dict(request.json) if request.json is not None else None,
                headers={
                    **(credentials or {}),
                    "Accept": request.accept,
                    "Accept-Encoding": "identity",
                    "User-Agent": USER_AGENT,
                },
                timeout=timeout,
                follow_redirects=False,
            ) as response:
                receipt["status"] = response.status_code
                if record_headers:
                    receipt["headers"] = {
                        key: value[:256]
                        for key, value in response.headers.items()
                        if key in _RECORDED_HEADERS
                    }
                encoding = response.headers.get("content-encoding", "identity")
                if encoding.strip().lower() != "identity":
                    # A decompressor can allocate a huge expansion before the
                    # decoded-byte limit sees it. This collector requests identity.
                    raise CollectionStopped("unsupported_encoding")
                body = bytearray()
                # Check every delivered chunk: a target chunk size can buffer a slow
                # trickle for longer than the cooperative run budget.
                for chunk in response.iter_bytes():
                    self.remaining()
                    if len(body) + len(chunk) > self._budget.max_bytes:
                        raise CollectionStopped("response_size")
                    body.extend(chunk)
                # Archive a completed bounded body before status handling or parsing.
                raw = bytes(body)
                receipt.update(sha256=self._archive.store(raw), bytes=len(raw), body_complete=True)
                # A receipt that already dates the attempt keeps that time.
                receipt.setdefault("observed_at", datetime.now(UTC).isoformat())
                self.remaining()
                return Answer(
                    raw,
                    response.status_code,
                    response.headers.get("retry-after"),
                    response.headers.get("content-type", "").split(";", 1)[0].strip().lower(),
                )
        except (httpx.TransportError, httpx.DecodingError) as exc:
            # The client error can hold the request, and so its credentials.
            raise TransportFailed(type(exc).__name__) from None


class Session:
    """Attempts for a paged source adapter, with a journal around each one."""

    def __init__(self, client: httpx.Client, archive: Archive, limits: Limits, clock: Clock):
        self.exchange = Exchange(client, archive, limits, clock)
        self.remaining, self.wait = self.exchange.remaining, self.exchange.wait
        self.responses: list[dict[str, object]] = []
        self.journal: AttemptJournal | None = None
        self.phase = "collect"
        self.attempt_guard: Callable[[], None] | None = None

    def request(
        self, request: SourceRequest, page: int, attempt: int
    ) -> tuple[bytes, int, str | None]:
        self.exchange.pace()
        if self.attempt_guard is not None:
            self.attempt_guard()
        receipt: dict[str, object] = {
            "page": page,
            "attempt": attempt,
            "observed_at": datetime.now(UTC).isoformat(),
            "body_complete": False,
            "phase": self.phase,
        }
        self.responses.append(receipt)
        if self.journal is not None:
            self.journal.started(receipt)
        try:
            answer = self.exchange.send(request, receipt, record_headers=True)
            return answer.body, answer.status, answer.retry_after
        except ArchiveError:
            receipt["failure"] = "archive_invalid"
            raise
        except OSError:
            receipt["failure"] = "archive_io"
            raise
        except TransportFailed as exc:
            receipt["failure"] = exc.kind
            raise
        except CollectionStopped as exc:
            receipt["failure"] = str(exc)
            raise
        except KeyboardInterrupt:
            receipt["failure"] = "interrupted"
            raise
        finally:
            if self.journal is not None:
                self.journal.finished(receipt)
