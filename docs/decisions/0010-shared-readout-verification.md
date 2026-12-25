# ADR-0010: One module closes and shapes the analytics readouts

## Status

Accepted by the owner, 2026-12-25 (architecture review, candidate 3).

## Context

The buyer, CPV and observed-change readouts each carried the same list of failure
translations and the same report envelope. All five exporters, including supplier/buyer
and citations, repeated the translation of request-file and publication failures. A reason
added to one copy could be missed in another, and nothing would notice.

## Decision

`nima.analytics.metric_readout` owns three shared pieces:

- `verifying` turns failures between reading a cohort and holding its report into one fixed reason.
- `exporting` does the same for reading the request file and publishing the report.
- `report` builds the envelope for the three cohort metrics.

They are plain functions and context managers. There is no registry or base class. Each
readout keeps its own cohort read, evaluation, evidence, quality wording and limits.
Commands, public names, report bytes and refusal reasons are unchanged.

## Consequences

Two differences are real, so they stay visible at the call site:

- CPV defines its own input error and passes it to `verifying`. Without that, refused CPV
  input would be reported as `analytics_evidence` instead of `analytics_input`.
- Citations publish under the `citation_` vocabulary.

Supplier/buyer and citation preparation do not use `verifying` or `report`. Supplier/buyer
lets an unexpected value error propagate and has a different envelope. Citations read two
sources. Rejected: one configurable readout entry point, which would hide those differences
behind flags.
