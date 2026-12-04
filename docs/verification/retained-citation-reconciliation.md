# Retained KIMDIS–Diavgeia citation reconciliation

Verified on 4 December 2026 using the retained 29 November follow-up cohort
and its restored copy. The input is one selected KIMDIS contract capture and
four exact Diavgeia commitment lookup captures. The existing
[citation readout](../runbooks/source-citations.md) and acceptance sidecar
provide the reproducible report. Source requests during this audit were zero.

| Check | Result |
|---|---|
| Original pages checked against reported byte lengths and SHA-256 | 27, including 23 KIMDIS pages and four Diavgeia originals |
| Source observations checked against their raw record locations | 1,122, including 1,118 KIMDIS contracts and four Diavgeia decisions |
| Exact reported citations | Four resolved, zero unresolved |
| Linked acts | All four published and of type `Β.1.3` |
| Cancelled contracts | Four other contracts in the selected KIMDIS cohort |
| Acceptance | `limited`, with `cancelled_records` as the sole limitation |

The audit reopened the records from their stored page hashes and JSON pointers.
It compared each KIMDIS `diavgeiaADA` directly with the corresponding Diavgeia
`ada`, checked the decision type and publication status from the original,
and reconciled the selected records and cancellation count with the sidecar.
The canonical report and sidecar matched their recorded hashes and the saved
restored outputs byte for byte. Running the audit against the original and
relocated archives also produced identical results. This run used retained
files. A new PostgreSQL replay was outside its execution scope.

The public report records aggregate counts. Record identifiers, raw hashes,
JSON pointers and the case-by-case results stay in the private audit output.
The pretty-printed copies used for UAT contain the same JSON values as the
canonical artifacts. Use the canonical artifacts for digest checks.

The existing citation request and pure model suite passed 66 selected cases.
A separate offline check exercised hand-computed resolved, missing target,
wrong decision type, unknown type and conflicting latest target cases on
synthetic records. These are regression examples rather than outcomes observed
in the retained cohort.

This checkpoint supports inspection of explicit citations within the selected
captures. Broader source coverage, numeric-use acceptance, and the GEMI profile
match review remain open.
