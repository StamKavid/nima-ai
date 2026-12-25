# ADR-0012: One home for the refresh rules, and no package cycle

## Status

Accepted by the owner, 2026-12-25 (architecture review, candidate 5, option B).

## Context

Three modules worked out when a seven-day pilot ends, two worked out which recent days to
collect again, and three decided whether the installed version and schedule match a saved
policy. They agreed, but nothing enforced it.

Storage also imported orchestration for those rules and to finish a request. That tied
`ingestion`, `intent`, `orchestration`, `projections` and `storage` into one import cycle.

## Decision

Step 1:

- `nima.refresh` owns the date and schedule rules and imports no other Nima module.
- `nima.storage.refresh.execution_failure` is the one compatibility check for saved policies.
- `refresh_progress` moves from storage to orchestration, because it finishes requests.

Step 2:

- `nima.collection` owns `collector` and `resume`. They were the only `ingestion` modules that
  import storage, so moving them ends the remaining cycle.
- `ENGINE_PREFIXES` in `scripts/dependency_graph.py` covers the new package. Without that, the
  rule against importing a concrete source would have stopped applying to the collector.
- The check that only `transport.py` sends source requests also covers the new package.

## Consequences

`nima.intent` keeps its own frozen versions and schedule. This repetition is deliberate: a
saved policy must stay readable, and be refused with a reason, after the current rules change.

No package cycle is recorded any more, and a test fails if one returns. Two module-level cycles
remain recorded: `egress.bootstrap`/`gateway` and `kimdis`/`kimdis_contracts`.

Saved policies, their digests, commands and reports are unchanged. Do not install a new
version on a machine while its seven-day pilot is running.
