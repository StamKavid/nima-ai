"""One explicit commitment metadata object through the shared ingestion engine."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self
from urllib.parse import quote

from nima.sources.base import (
    DEFAULT_MAX_BYTES,
    INVALID,
    NormalizedPage,
    PayloadSource,
    QueryPayload,
    SourceProvenance,
    SourceRequest,
    SourceRequestError,
)
from nima.sources.diavgeia import (
    DOCUMENTATION_URL,
    LICENSE,
    decision_url,
    normalize_decision_page,
)
from nima.sources.diavgeia_commitments import (
    DECISION_TYPE,
    NORMALIZER_VERSION,
    normalize_commitment_record,
)

REGISTRY_KEY = "diavgeia-commitment-lookup"
CONNECTOR_VERSION = "diavgeia-commitment-lookup-v1"


@dataclass(frozen=True)
class CommitmentLookupQuery:
    ada: str

    def __post_init__(self) -> None:
        decision_url(self.ada)

    def payload(self) -> dict[str, object]:
        return {"ada": self.ada, "decisionType": DECISION_TYPE}


class CommitmentLookupAdapter:
    name = "diavgeia"
    connector_version = CONNECTOR_VERSION
    normalizer_version = NORMALIZER_VERSION

    def __init__(self, query: PayloadSource | None = None) -> None:
        self._query: CommitmentLookupQuery | None = None
        if query is not None:
            value = query.payload()
            ada = value.get("ada")
            if not isinstance(ada, str):
                raise ValueError("Invalid saved lookup query")
            parsed = CommitmentLookupQuery(ada)
            if value != parsed.payload():
                raise ValueError("Invalid saved lookup query")
            self._query = parsed

    @classmethod
    def from_payload(cls, payload: Mapping[str, object]) -> Self:
        return cls(QueryPayload(payload))

    def _bound_query(self) -> CommitmentLookupQuery:
        if self._query is None:
            raise ValueError("this adapter was created without a query")
        return self._query

    def query_payload(self) -> dict[str, object]:
        return self._bound_query().payload()

    @property
    def provenance(self) -> SourceProvenance:
        ada = self._bound_query().ada
        return SourceProvenance(quote(decision_url(ada), safe=":/"), DOCUMENTATION_URL, LICENSE)

    def request_for(self, page: int) -> SourceRequest:
        if type(page) is not int or page != 0:
            raise SourceRequestError(INVALID)
        return SourceRequest("GET", self.provenance.endpoint, {}, None, "application/json")

    def normalize_page(self, raw: bytes, *, max_bytes: int = DEFAULT_MAX_BYTES) -> NormalizedPage:
        ada = self._bound_query().ada
        return normalize_decision_page(
            raw, max_bytes, ada, DECISION_TYPE, normalize_commitment_record
        )
