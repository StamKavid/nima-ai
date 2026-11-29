"""One explicit HTTP proxy for KIMDIS pilot collection."""

import os
from urllib.parse import urlsplit

import httpx

from nima.storage.workflows import WorkflowError


def pilot_client() -> httpx.Client:
    url = os.environ.get("NIMA_KIMDIS_PILOT_PROXY_URL", "")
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
        raise WorkflowError("pilot_proxy_required") from None
    return httpx.Client(transport=transport, trust_env=False, follow_redirects=False)
