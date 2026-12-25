# ADR-0012: One home for the refresh rules, and no package cycle

## Status

Accepted by the owner, 2026-12-25 (architecture review, candidate 5, option B). Step 1 is
implemented; step 2 is planned.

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

Step 2, in its own change: move `collector` and `resume` out of `ingestion`. They are its only
modules that import storage, so the remaining cycle of `ingestion`, `intent` and `storage`
ends. `ENGINE_PREFIXES` in `scripts/dependency_graph.py` must cover their new package, or the
rule against importing a concrete source would stop applying to them.

## Consequences

`nima.intent` keeps its own frozen versions and schedule. This repetition is deliberate: a
saved policy must stay readable, and be refused with a reason, after the current rules change.

Saved policies, their digests, commands and reports are unchanged. Do not install a new
version on a machine while its seven-day pilot is running.
