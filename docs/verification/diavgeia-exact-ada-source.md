# Exact-ADA commitment source: offline engine checkpoint

Candidate implementing the source portion of the owner-reviewed
[exact-ADA contract](../specs/SPEC-diavgeia-pilot.md#proposed-follow-up-exact-ada-metadata-lookup),
after verified #250 on main `fae9ac0`. No decision/search API request is made.
This is not the full analytics-admission or real two-source checkpoint.

The new registry key is `diavgeia-commitment-lookup`, connector
`diavgeia-commitment-lookup-v1`, retaining normalization
`diavgeia-commitment-v1`. The closed query contains one exact ADA and commitment
type `Β.1.3`. It permits only page zero, a fixed official metadata endpoint with
one encoded path component, no query parameters or body and JSON output.

ADA URL validation from the counts-only lookup and existing commitment
normalization are reused.
The shared engine, database schema, transport, schedules, source budgets and
historical search/discovery paths are unchanged. A target mismatch fails the
page; an unsupported type or invalid record is quarantined. Unknown optional
values, status/version, correction reference and separate source clocks retain
their existing meanings. Personal names/tax numbers are not newly projected.

Original bytes are archived before parsing. A direct metadata object has the root
JSON pointer `""`; no search envelope is manufactured. Parsed source content keeps
the existing hash semantics. Identical objects from search and lookup share one
content version while each observation retains its own run/page evidence. One
complete lookup means the explicit target only, not publisher/organisation coverage.

## Actual offline verification

Synthetic HTTP tests cover encoded/unsafe identifiers, closed/copy-safe saved
queries, extra-page refusal, strict JSON/size/depth, wrong targets/types and record
quarantine, all supported statuses, exact amounts and personal-data minimization.
The new adapter has 100% line/branch coverage in the focused source suite.

Owned PostgreSQL 17 tests exercise real archive/storage/outbox paths: source
identity and root evidence, A→B→A version reuse, completed resume without HTTP,
search/lookup deduplication, narrow-reader replay, identical retry/relocation,
missing-original refusal and unchanged SQL on reads. Simulated 302/404/503 and a
wrong target archive once without creating an observation. Fixtures are synthetic;
these results establish neither current endpoint availability nor a real match.

Installed-wheel proof, mutations, full gates/audit and exact-head hosted results
are recorded in the delivery PR when actually completed. Private receipts remain
outside Git. No human source review, metric certificate or release is inferred.

## Supported boundary and next step

This checkpoint exposes the bound adapter through the Python source registry and
existing engine/replay APIs. Rebuild it from the saved connector/query using
`adapter_from_run` before replay. No acquisition command is added; the older
`diavgeia-decisions` command remains counts-only discovery. Existing unbound
archive CLI construction is not an admitted interface for this query-bound source.

Current citation snapshot/acceptance profiles explicitly reject lookup runs, proven
by native tests. Next, review compatible citation-policy evolution and command
query binding, then implement native readout/acceptance parity without stranding
historical sidecars. Do not simply add this connector to a global policy and change
every saved policy hash. Only after that complete path is reviewed may a separate
exact-target/endpoint/cap/route live plan be approved. The older window proposal
is on hold; public metadata access is not an anonymity attestation.
