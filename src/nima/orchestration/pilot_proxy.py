"""One explicit HTTP proxy for KIMDIS pilot collection."""

import os

import httpx

from nima.ingestion.route import RouteError, proxy_client
from nima.storage.workflows import WorkflowError


def pilot_client() -> httpx.Client:
    try:
        return proxy_client(os.environ.get("NIMA_KIMDIS_PILOT_PROXY_URL", ""))
    except RouteError:
        raise WorkflowError("pilot_proxy_required") from None
