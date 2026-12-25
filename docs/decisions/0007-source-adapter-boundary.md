# ADR-0007: Sources plug into the engine through an adapter that owns the request

## Status

Accepted by the owner, 2026-11-20 (specs approved; delivered in #154-#159).

## Context

The acquisition engine parsed, stored and replayed pages as KIMDIS only. It sent every
request to the KIMDIS endpoint, wrote KIMDIS provenance into every manifest and could reload
only a KIMDIS-shaped run query. A second real source would have archived false provenance and
sent requests to the wrong host.

## Decision

A source is an adapter implementing `nima.sources.base.SourceAdapter`. The adapter owns what is
asked (`request_for`, `provenance`, `query_payload`, `normalize_page`); the engine owns how it
is asked and what happens to the answer (limits, retry, archive-before-parse, checkpoints,
resume, replay). Requests are refused before any run, file or network call unless `https`,
free of credentials/query/fragment, equal to the declared endpoint, and body-free for GET.
Resume rebuilds the adapter from the stored `connector_version` through the registry; there is
no migration. KIMDIS wire request, manifests, rows and sidecars stay byte-identical, pinned by
characterisation tests from unmodified main. Engine packages import no source constants; a
shrink-only dependency baseline enforces it.

## Consequences

A new source needs an adapter, a registry entry, synthetic fixtures and conformance tests, not
engine changes. Downstream code still enumerates `kimdis` and `gemi`; a third source ingests and
replays but does not flow onward until a spec names a dataset. Cursor-paged requests, a
per-source CLI and machine-comparable licences are deferred with triggers in
`docs/specs/SPEC-source-neutral-collection.md`. Alternative rejected: a `source` column on runs, which
needs a migration and gains nothing while `connector_version` identifies the adapter.

## Amendment, 2026-12-25

Accepted by the owner. The decision named the engine as owner of how a request is made, but
three copies of that code existed: paged collection, GEMI lookups and Diavgeia lookups. Only
the first identified Nima; the other two sent the HTTP library's default name.

`Exchange` in `ingestion/transport.py` is now the only code in `ingestion` that sends a
request. It owns pacing, the time and size budgets, identity encoding, the refusal to follow
redirects, archive-before-parse and one User-Agent for every source. Callers keep their
receipts, retry rules and the meaning of a status, because those differ by source. A
credential is passed to `Exchange.send` beside the `SourceRequest`, never inside it, so a
request can be printed or stored without exposing a key.
