"""A loopback HTTP view over one immutable, verified buyer cohort."""

import hashlib
import json
import os
from importlib.resources import files
from pathlib import Path
from typing import TypedDict

import uvicorn
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from nima.analytics.result import MAX_RESULT_BYTES
from nima.identity import AssessmentError
from nima.identity.artifacts import encode
from nima.views.buyer_evidence import prepare_buyer_evidence_view
from nima.views.request import ViewError, read_config

FORMAT = "nima-buyer-dossier-v1"
DOSSIER_PATH = "/v1/buyer-dossier"
ORIGINALS_PATH = DOSSIER_PATH + "/originals"
MAX_DOSSIER_BYTES = 2 * MAX_RESULT_BYTES
PRIVATE_HEADERS = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}
PAGE_HEADERS = {
    **PRIVATE_HEADERS,
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; "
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


def create_app(dsn: str, config: Path) -> FastAPI:
    entries = read_config(config)
    if len(entries) != 1:
        raise ViewError("view_input")
    prepared = prepare_buyer_evidence_view(dsn, entries)
    (entry,) = prepared.entries
    originals = dict(prepared.originals)
    document: BuyerDossier = {
        "version": FORMAT,
        "label": entry.label,
        "readout": json.loads(entry.report_body),
        "readout_sha256": hashlib.sha256(entry.report_body).hexdigest(),
        "assessment": json.loads(entry.assessment_body),
        "insight_status": entry.status,
        "originals": [
            {"sha256": digest, "byte_length": len(raw), "url": f"{ORIGINALS_PATH}/{digest}"}
            for digest, raw in originals.items()
        ],
    }
    try:
        body = encode(document, limit=MAX_DOSSIER_BYTES)
    except AssessmentError:
        raise ViewError("view_limit") from None

    app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None, redirect_slashes=False)
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"], www_redirect=False
    )
    assets = files("nima.views").joinpath("assets")
    page_body = assets.joinpath("dossier.html").read_bytes()
    static = {
        "dossier.css": (assets.joinpath("dossier.css").read_bytes(), "text/css"),
        "dossier.js": (assets.joinpath("dossier.js").read_bytes(), "text/javascript"),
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
        if request.scope["query_string"]:
            raise HTTPException(400, "dossier_query_not_supported")
        return Response(body, media_type="application/json", headers=PRIVATE_HEADERS)

    @app.get(ORIGINALS_PATH + "/{sha256}")
    async def original(request: Request, sha256: str) -> Response:
        if request.scope["query_string"]:
            raise HTTPException(400, "dossier_query_not_supported")
        raw = originals.get(sha256)
        if raw is None:
            raise HTTPException(404, "dossier_original_not_found")
        return Response(
            raw,
            media_type="application/octet-stream",
            headers={
                **PRIVATE_HEADERS,
                "Content-Disposition": f'attachment; filename="{sha256}.body"',
            },
        )

    return app


def serve(config: Path, port: int) -> int:
    try:
        if not 1 <= port <= 65535:
            raise ViewError("view_input")
        app = create_app(os.environ.get("NIMA_DATABASE_URL", ""), config)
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
