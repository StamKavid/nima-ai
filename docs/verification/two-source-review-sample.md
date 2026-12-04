# Two-source manual review sample

Prepared on 4 December 2026 for the data and metric review in the
[v1.0 release contract](../specs/SPEC-release-v1.0.md#proposed-measurable-release-tests).
The source-only packet has 50 distinct records, 66 observations, and 22 original
pages. It combines the [retained exact-citation cohort](retained-citation-reconciliation.md)
and the [same-query KIMDIS pair](same-query-change-pilot.md). No source requests
were made.

| Review group | Distinct records | Task |
|---|---:|---|
| Complete same-query KIMDIS pair | 16 | Hand-check the reported supplier and buyer, CPV and time buckets, joint participation and earlier/later values for U1–U4 |
| Exact citation cases | 8 | Match four contract publications to their four Diavgeia decisions by the original ΑΔΑ and inspect the decision type and publication status |
| Cancelled KIMDIS publications | 4 | Inspect the reported cancellation flag and how it affects use of the cohort |
| KIMDIS publications with an unassessed supplier identifier | 6 | Check the reported identifier and country against the eligibility rule |
| Joint-supplier KIMDIS publications | 6 | Compare supplier participation and publication counts at their own grains |
| Remaining KIMDIS sample | 10 | Inspect buyer, date, CPV, amount and archive pointers across further source records |

The selection includes the entire repeat pair and all exact citation and cancelled
cases from the citation readout. Remaining strata take unused publications in
stable source-ID order, then fill the balance in SHA-256 order of source IDs.
The optional missing-CPV-or-date stratum contributed zero rows under the
selection rule. Synthetic unknown and conflict cases remain separate from this
real-source packet.

The private packet contains blank review fields, source cards, and each referenced
original response. Source cards preserve the original date text, identifier and
CPV fields, amount fields rendered without binary float conversion, and the
hash and JSON pointer for each observation. The generating run was repeated
with identical outputs. All 22 packaged originals were hash-verified after
packaging. Outcome fields remain blank until a reviewer checks the source.

Reviewers should record the checked scope, disagreements and any unavailable
fields in the private worksheet. The packet prepares the independent review.
Human sign-off, coverage beyond the selected captures and metric certification
remain open.
