# ADR-0011: The private publisher is its own leaf module

## Status

Accepted by the owner, 2026-12-25 (architecture review, candidate 4).

## Context

The encoder and no-clobber publisher for private reports lived in `nima.identity.artifacts`.
Their size limit and error lived in `nima.identity`. Analytics, acceptance, metadata, views
and insights had to import the identity package only to write a file, which hid which code
really depends on identity.

## Decision

`nima.publication` owns `encode`, `publish`, `MAX_REPORT_BYTES` and `PublicationError`. It
imports no other Nima module. `nima.identity.artifacts` is removed, with no alias.

`AssessmentError` stays in identity for cohort refusals and is a subclass of
`PublicationError`. A handler for the publisher's error therefore still catches the cohort
refusals it caught before. Reason codes, file names, permissions and bytes are unchanged,
including the old `assessment_limit` code, because commands print it.

## Consequences

Outside identity, only the graph package and the command line import it, and
`tests/test_publication.py` fails if that grows.

`nima.evidence.artifacts` stays separate. It publishes named files into an evidence archive,
syncs parent directories and reports `EvidenceError`. Merging the two would change a crash
guarantee or an error vocabulary. Specs and history written before this change keep the old
module path.
