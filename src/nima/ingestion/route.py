"""The network route a source request leaves by, chosen by the operator and never by default.

A source must not see the operator's home or office address (docs/SECURITY.md). This code cannot
tell which network a machine is on, so it refuses to guess: a run names a proxy, or the operator
states that this machine's own connection is approved.
"""

import os
from urllib.parse import urlsplit

import httpx

PROXY_SETTING = "NIMA_SOURCE_PROXY_URL"
ROUTE_SETTING = "NIMA_SOURCE_ROUTE"
APPROVED_HOST = "approved-host"


class RouteError(ValueError):
    """A fixed reason; a proxy URL can hold credentials, so it is never echoed."""

    def __init__(self) -> None:
        self.reason = "source_route_required"
        super().__init__(self.reason)


def proxy_client(url: str) -> httpx.Client:
    """One explicit HTTP proxy, with no environment routing, redirects or transport retries."""
    try:
        parts = urlsplit(url)
        if (
            any(ch.isspace() or ord(ch) < 32 for ch in url)
            or parts.scheme not in {"http", "https"}
            or not parts.hostname
            or not 1 <= (parts.port if parts.port is not None else 80) <= 65535
            or parts.path not in {"", "/"}
            or parts.query
            or parts.fragment
        ):
            raise ValueError
        transport = httpx.HTTPTransport(proxy=url, trust_env=False, retries=0)
    except (httpx.InvalidURL, ValueError):
        raise RouteError from None
    return httpx.Client(transport=transport, trust_env=False, follow_redirects=False)


def source_client() -> httpx.Client:
    """The client for a run that may contact a source; refuses unless exactly one route is set."""
    proxy, route = os.environ.get(PROXY_SETTING, ""), os.environ.get(ROUTE_SETTING, "")
    if proxy and not route:
        return proxy_client(proxy)
    if route == APPROVED_HOST and not proxy:
        # A managed host may itself require its environment proxy, so keep HTTPX's defaults.
        return httpx.Client()
    raise RouteError


def _refuse(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("A completed run has no source route", request=request)


def offline_client() -> httpx.Client:
    """For a completed run, which only re-checks its archive: any request fails."""
    return httpx.Client(transport=httpx.MockTransport(_refuse))
