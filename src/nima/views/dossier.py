"""A loopback HTTP view over bounded, immutable buyer cohorts."""

import hashlib
import json
import os
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from typing import TypedDict

import uvicorn
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from nima.analytics.result import MAX_RESULT_BYTES
from nima.publication import PublicationError, encode
from nima.views.buyer_evidence import prepare_buyer_evidence_view
from nima.views.models import PreparedViewEntry
from nima.views.request import ViewError, read_config
from nima.views.shared import read_companies, shared_document

FORMAT = "nima-buyer-dossier-v1"
DOSSIER_PATH = "/v1/buyer-dossier"
ORIGINALS_PATH = DOSSIER_PATH + "/originals"
DOSSIERS_PATH = "/v1/buyer-dossiers"
MAX_DOSSIER_BYTES = 2 * MAX_RESULT_BYTES
PRIVATE_HEADERS = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}
PAGE_HEADERS = {
    **PRIVATE_HEADERS,
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; "
        "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
    ),
}


class OriginalLink(TypedDict):
    sha256: str
    byte_length: int
    url: str


class BuyerDossier(TypedDict):
    version: str
    label: str
    readout: dict[str, object]
    readout_sha256: str
    assessment: dict[str, object]
    insight_status: str
    originals: list[OriginalLink]


@dataclass(frozen=True)
class Snapshot:
    body: bytes
    originals: dict[str, bytes]


def _snapshot(
    entry: PreparedViewEntry,
    readout: dict[str, object],
    digest: str,
    originals: dict[str, bytes],
    scope: str,
) -> Snapshot:
    document: BuyerDossier = {
        "version": FORMAT,
        "label": entry.label,
        "readout": readout,
        "readout_sha256": digest,
        "assessment": json.loads(entry.assessment_body),
        "insight_status": entry.status,
        "originals": [
            {"sha256": key, "byte_length": len(raw), "url": f"{scope}/originals/{key}"}
            for key, raw in originals.items()
        ],
    }
    try:
        return Snapshot(encode(document, limit=MAX_DOSSIER_BYTES), originals)
    except PublicationError:
        raise ViewError("view_limit") from None


def _accept_no_query(request: Request) -> None:
    if request.scope["query_string"]:
        raise HTTPException(400, "dossier_query_not_supported")


def _original(snapshot: Snapshot, sha256: str) -> Response:
    raw = snapshot.originals.get(sha256)
    if raw is None:
        raise HTTPException(404, "dossier_original_not_found")
    return Response(
        raw,
        media_type="application/octet-stream",
        headers={**PRIVATE_HEADERS, "Content-Disposition": f'attachment; filename="{sha256}.body"'},
    )


def create_app(
    dsn: str, config: Path, *, companies: Path | None = None, show_private_data: bool = False
) -> FastAPI:
    """Participants' view unless the operator asks for their own; the default hides more."""
    if show_private_data and companies is not None:
        raise ViewError("view_input")
    confirmed = read_companies(companies)
    prepared = prepare_buyer_evidence_view(dsn, read_config(config))
    pool = dict(prepared.originals)
    snapshots: dict[str, Snapshot] = {}
    listing = []
    first = None
    for entry in prepared.entries:
        report = json.loads(entry.report_body)
        digest = hashlib.sha256(entry.report_body).hexdigest()
        listing.append({"id": digest, "label": entry.label})
        if not show_private_data:
            try:
                body = encode(shared_document(entry, digest, confirmed), limit=MAX_DOSSIER_BYTES)
            except PublicationError:
                raise ViewError("view_limit") from None
            snapshots[digest] = Snapshot(body, {})
            first = first or snapshots[digest]
            continue
        keys = {page["raw_sha256"] for page in report["verified_pages"]}
        originals = {key: pool[key] for key in sorted(keys)}
        scope = f"{DOSSIERS_PATH}/{digest}"
        snapshots[digest] = _snapshot(entry, report, digest, originals, scope)
        if first is None:
            first = _snapshot(entry, report, digest, originals, DOSSIER_PATH)
    if first is None:
        raise ViewError("view_contract")
    primary = first
    index_body = encode({"version": "nima-buyer-dossier-index-v1", "entries": listing})

    app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None, redirect_slashes=False)
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"], www_redirect=False
    )
    assets = files("nima.views").joinpath("assets")
    page_body = assets.joinpath("dossier.html").read_bytes()
    static = {
        "dossier.css": (assets.joinpath("dossier.css").read_bytes(), "text/css"),
        "dossier.js": (assets.joinpath("dossier.js").read_bytes(), "text/javascript"),
        "geologica.ttf": (assets.joinpath("geologica.ttf").read_bytes(), "font/ttf"),
    }

    @app.get("/")
    async def page() -> Response:
        return Response(page_body, media_type="text/html", headers=PAGE_HEADERS)

    @app.get("/assets/{name}")
    async def asset(name: str) -> Response:
        resource = static.get(name)
        if resource is None:
            raise HTTPException(404, "dossier_asset_not_found")
        content, media_type = resource
        return Response(content, media_type=media_type, headers=PRIVATE_HEADERS)

    @app.get(DOSSIER_PATH)
    async def dossier(request: Request) -> Response:
        _accept_no_query(request)
        return Response(primary.body, media_type="application/json", headers=PRIVATE_HEADERS)

    @app.get(ORIGINALS_PATH + "/{sha256}")
    async def original(request: Request, sha256: str) -> Response:
        _accept_no_query(request)
        return _original(primary, sha256)

    @app.get(DOSSIERS_PATH)
    async def index(request: Request) -> Response:
        _accept_no_query(request)
        return Response(index_body, media_type="application/json", headers=PRIVATE_HEADERS)

    def selected(dossier_id: str) -> Snapshot:
        snapshot = snapshots.get(dossier_id)
        if snapshot is None:
            raise HTTPException(404, "dossier_not_found")
        return snapshot

    @app.get(DOSSIERS_PATH + "/{dossier_id}")
    async def selected_dossier(request: Request, dossier_id: str) -> Response:
        _accept_no_query(request)
        return Response(
            selected(dossier_id).body, media_type="application/json", headers=PRIVATE_HEADERS
        )

    @app.get(DOSSIERS_PATH + "/{dossier_id}/originals/{sha256}")
    async def selected_original(request: Request, dossier_id: str, sha256: str) -> Response:
        _accept_no_query(request)
        return _original(selected(dossier_id), sha256)

    return app


def serve(
    config: Path, port: int, *, companies: Path | None = None, show_private_data: bool = False
) -> int:
    try:
        if not 1 <= port <= 65535:
            raise ViewError("view_input")
        app = create_app(
            os.environ.get("NIMA_DATABASE_URL", ""),
            config,
            companies=companies,
            show_private_data=show_private_data,
        )
    except ViewError as error:
        print(json.dumps({"status": "failed", "failure": str(error)}))
        return 2 if str(error) == "view_input" else 1
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=port,
        proxy_headers=False,
        access_log=False,
        limit_concurrency=8,
        ws="none",
    )
    return 0
