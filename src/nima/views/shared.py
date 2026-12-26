"""The dossier a participant may see: no supplier tax number unless an operator confirmed it.

A sole trader's tax number identifies a person, and nothing published by the tax authority says
how to recognise one from the number. So every number is hidden unless the operator lists it as a
company's. The document is built from named fields, never by removing fields from the private one,
so a field added to a readout later stays private until someone adds it here.
"""

import json
from pathlib import Path

from nima.analytics.request import (
    RequestError,
    constant_hook,
    pairs_hook,
    read_private_request,
)
from nima.semantics.parties import valid_tax_id
from nima.views.models import PreparedViewEntry
from nima.views.request import ViewError

SHARED_FORMAT = "nima-buyer-dossier-shared-v1"
COMPANIES_FORMAT = "nima-confirmed-companies-v1"


def _decode(body: bytes) -> frozenset[str]:
    try:
        document = json.loads(
            body.decode("utf-8"), object_pairs_hook=pairs_hook, parse_constant=constant_hook
        )
    except (ValueError, RecursionError):
        raise RequestError("analytics_input") from None
    if (
        not isinstance(document, dict)
        or set(document) != {"version", "tax_numbers"}
        or document["version"] != COMPANIES_FORMAT
        or not isinstance(document["tax_numbers"], list)
        or not all(valid_tax_id(number) for number in document["tax_numbers"])
    ):
        raise RequestError("analytics_input")
    return frozenset(f"GR:{number}" for number in document["tax_numbers"])


def read_companies(path: Path | None) -> frozenset[str]:
    """Supplier keys the operator confirmed as companies; no file means none."""
    if path is None:
        return frozenset()
    try:
        return read_private_request(path, _decode)
    except RequestError:
        raise ViewError("view_input") from None


def shared_document(
    entry: PreparedViewEntry, digest: str, companies: frozenset[str]
) -> dict[str, object]:
    report = json.loads(entry.report_body)
    result = report["metric"]["result"]
    names = {
        supplier["supplier_key"]: supplier["supplier_key"]
        if supplier["supplier_key"] in companies
        else f"Supplier {number}"
        for number, supplier in enumerate(result["suppliers"], 1)
    }
    return {
        "version": SHARED_FORMAT,
        "label": entry.label,
        "readout_sha256": digest,
        "readout": {
            "request": {
                "buyer": report["request"]["buyer"],
                "observation_cutoff": report["request"]["observation_cutoff"],
                "run_ids": report["request"]["run_ids"],
            },
            "quality": {"source_current": report["quality"]["source_current"]},
            "metric": {
                "result": {
                    **{
                        key: result[key]
                        for key in ("buyer_records", "resolved_records", "unresolved_records")
                    },
                    "suppliers": [
                        {
                            "supplier_key": names[supplier["supplier_key"]],
                            "record_count": supplier["record_count"],
                            "source_ids": supplier["source_ids"],
                        }
                        for supplier in result["suppliers"]
                    ],
                    "records": [
                        {
                            "source_id": record["source_id"],
                            "supplier_keys": [names[key] for key in record["supplier_keys"]],
                        }
                        for record in result["records"]
                    ],
                }
            },
            "evidence": [
                {
                    key: row[key]
                    for key in (
                        "source_id",
                        "selection",
                        "run_id",
                        "page_number",
                        "json_pointer",
                        "observed_at",
                    )
                }
                for row in report["evidence"]
            ],
            "verified_pages": [],
        },
        "assessment": {
            "assessment": {
                "status": json.loads(entry.assessment_body)["assessment"]["status"],
            }
        },
        "insight_status": entry.status,
        "originals": [],
    }
