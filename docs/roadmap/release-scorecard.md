# Release scorecard (v1.0 gates R1-R10)

Check the [release contract](../specs/SPEC-release-v1.0.md) against evidence, not
PR counts or test coverage. No gate is Passed and the package remains `0.0.1`.

**Snapshot · 2026-12-04**, merged baseline `e3b1efb` after #279. See
[current progress](../progress.md) for the owner-observed macOS cycle, the
off-host restores and the remaining data-first work.

## Status meanings

Started means some evidence exists but substantial gate proof is missing. Partial
means working capability lacks required proof. Mostly means a named final item
remains. Passed requires every proof in the contract; none meets that bar yet.
Gate updates require evidence in a merged change. Source coverage, a data-fitness
outcome, internal metric certification and analyst usefulness are different claims.

## Gates and the next evidence

| Gate | Status | Evidence now | Missing proof / next action |
|---|---|---|---|
| R1 Acquisition | Partial | KIMDIS bounded collector, Diavgeia adapters and [four verified exact ΑΔΑ citations](../verification/retained-citation-reconciliation.md), GEMI profile and AFM paths with prior live proof | The [registry coverage baseline](../verification/retained-gemi-coverage.md) identified 819 eligible reported AFMs. Verified GEMI archives for cohort linkage, representative source coverage and current freshness remain open |
| R2 Evidence and lineage | Mostly | Immutable originals/versions, archive replay and [verified Cloud-to-Mac recovery](../operations/backup-restore.md#mac-off-host-rehearsal) of both the historical pilot and the current-schema KIMDIS–Diavgeia bundle with byte-identical results | A restore timed against the [recovery targets](../operations/backup-restore.md#recovery-targets) and verified restore coverage for authenticated GEMI evidence |
| R3 Quality and deduplication | Partial | Five per-use acceptance consumers, injected-failure proof, citation history #235, four resolved exact ΑΔΑ links (#251–#252), limited acceptance for the retained citation cohort due to cancelled records; real U4 pair with nine ordering-only changes | Representative two-feed review and additional real value, missing and conflict cases |
| R4 DataOps | Partial | After a missed WSL tick, the owner observed one completed scheduled KIMDIS cycle on macOS on 4 December with one reconciled query date and zero gaps. The workflow recorded one attempt and the archive check verified the committed page | Observe seven consecutive scheduled daily cycles per activated daily feed and document late-change behavior and operational recovery |
| R5 Four certified metrics | Partial | U1/U2/U4 draft and U3 provisionally reviewed providers, reference SQL and readouts; real U1-U3 arithmetic, U4 negative control and actual same-query 0/9/0/7 comparison reconciled; [catalogue](../semantics/metric-catalogue.md) | All four remain uncertified: real-source hand reconciliation, remaining definition/case review and recorded certification. Content changes here are ordering diagnostics, not economic events |
| R6 Insights | Partial | First versioned U3 insight library/CLI/export delivered in #242, fresh verification, tied/overlapping participation and explicit no-answer states; real ready/draft and limited cohorts reproduce after restore | Human certification; remaining insight families and product usefulness. Draft/reviewed definition-policy compatibility is delivered in #248/#249. Certified positive composition is fixture-only |
| R7 Serving | Partial | Bounded CLI/export and local read-only buyer dossiers, selector, direct original downloads and owner UAT (#260, #262–#264, #270) | Company search/profile, broader serving scope and actual analyst task navigation |
| R8 Operations/security | Partial | Narrow role profiles, immutable/TRUNCATE guards, migrations/upgrade checks, fictional SSH access/revocation (#265–#269) and off-host restores for the historical and two-source bundles | Intended-host rollout review, retention, a restore timed against the [recovery targets](../operations/backup-restore.md#recovery-targets), effective branch protection and signing decision. The branch-rule check on 2026-12-26 found none in force |
| R9 Product/performance | Started | Retained-source audit, supported company-key SQL readout, and synthetic 100,000-observation WSL fixture with 10 concurrent readers at 0.143s p95 | Representative two-feed audit, declared performance envelope, three consenting analysts and manual baselines |
| R10 Release reproducibility | Started | Wheel/sdist, isolated installed-wheel/native checks, migration and same-host restore proof, exact-head hosted CI | Versioned release manifest, clean-host end-to-end rehearsal, release upgrade/restore instructions and explicit owner release approval |

## Acceptance scenarios U1-U5

| Scenario | Current evidence |
|---|---|
| U1 repeat reported participation | Retained cohort: nine selected publications/one buyer in 77, limited. New buyer/day: one reported company-key publication/one buyer in 16, ready for that use |
| U2 reported CPV/month | Retained: 74 cells / 90 memberships / 77 publications, ready. New whole buyer/day: 32 cells / 74 memberships / 16 publications, ready |
| U3 buyer concentration | Retained: 75 resolved/two unresolved, top share 9/75, limited. New whole buyer/day: 16 resolved/zero unresolved, 16 supplier keys, six joint records, 24 participations, top share 4/16, ready |
| U4 observed change | Same-query pair: ready, 0 added / 9 changed / 0 missing / 7 unchanged, independently reconciled; all nine source-content differences are array order only under diagnostic. Earlier incomparable pair remains a negative control |
| U5 evidence/export | Retained report parity plus all four current reports/acceptance sidecars reproduced from native dump/relocated archives; independent raw checks pass; human retrieval/usefulness remains open |

Overlapping CPV cells and joint participations cannot be summed as distinct
contracts. The 77-record selection has one buyer by design and is not a national
market or competitor sample. U3 is provisionally reviewed; U1/U2/U4 remain draft. No metric is certified.

## Commercial-company case and sources

The retained METLEN archive has nine publication IDs, six buyer keys and six
award references; four publications share one award reference. All nine rows
match current normalization, with no unexplained discrepancy. It reports no
Diavgeia citation and its historical `vatNumber` query is outside the current
saved-query contract. The separate approved supported buyer/day capture now proves
a real company-key SQL path: one matching publication among 16. Its 160 raw field
comparisons pass and all three reports reproduce after isolated restore. That
company publication overlaps the earlier nine and has unchanged normalized fields;
do not add it as a tenth distinct publication. U2/U3 cover the whole buyer/day.
The response HTTP Date precedes observation; current freshness is unestablished.
No legal identity, revenue total or positive cross-source relation was inferred.

KIMDIS is reproducible for the retained scope. Prior Diavgeia award and commitment
pilots remain documented historical evidence; no Diavgeia capture manifest was
found in the bounded retained-workspace inventory. GEMI has prior profile/AFM pilot
proof; this checkpoint does not exercise registry access. CPV is reported
procurement classification, not exhaustive company-sector/KAD classification.
KAD, TED and data.gov.gr are not acquired by this checkpoint.

## Next actions

1. Review the [company profile field specification](../product/company-profile-data.md).
   When implementation resumes, select the retained cohort and reconcile identity
   and supported fields to originals before widening the graph or analytics.
2. Complete human U3 reconciliation with the
   [existing packet](../verification/u3-owner-review-packet.md) and a representative
   two-feed evidence review. The exact-ΑΔΑ cohort supports citation inspection.
3. Observe one consenting analyst with the
   [task protocol](../product/buyer-evidence-task-protocol.md). Record the manual
   baseline, observed problems and assistance. The release contract calls for
   three sessions.
4. Collect actual schedule and recovery evidence on the intended host. Review
   off-host restore before releasing a hosted pilot.

## Historical foundation rubric — 2026-11-21

This historical score has **not** been re-scored for the 2026-11-27 checkpoint;
it is not current release completion. Use the gate evidence above.

The [older rubric](analytics-readiness.md) is a planning judgement of the single-operator analytics
foundation with fixed weights. It stood at about 65 out of 100 at #147 and was pending re-scoring.
This is the maintainer's re-score on the same weights; the owner may adjust any line.

| Capability | Weight | Was | Now | Why |
|---|---:|---:|---:|---|
| Source integration and coverage | 20 | 6 | 7 | GEMI profile path proven live for one company; still one feed at scale |
| Ingestion and versioned storage | 15 | 14 | 14 | Adapter boundary and source-neutral collection are architecture; first real revisions observed |
| Data quality and deduplication | 15 | 13 | 13 | Real formats measured; dataset acceptance checks still absent |
| Lineage and reproducibility | 10 | 9 | 9 | Unchanged |
| Semantic definitions and references | 15 | 9 | 11 | Shared selection, party keys, measured time model, three draft metrics with parity; none reviewed |
| Analytics delivery and user proof | 10 | 4 | 4 | No new delivery surface; no analyst task |
| DataOps and operations | 15 | 10 | 12 | Policy health, access audit, role profiles and TRUNCATE guards delivered; off-host recovery and schedules open |
| **Total** | **100** | **65** | **70** | Not v1.0 completion |

## Check it yourself

- Hosted CI on main: `gh run list --branch main` and read the jobs of the newest head, not a cancelled
  intermediate run.
- The first metric did not move: `uv run pytest tests/test_semantic_pins.py`.
- Metric parity: `uv run pytest tests/test_cpv_period.py tests/test_buyer_concentration.py tests/test_semantics.py`
  with `NIMA_TEST_DSN` pointing at a disposable PostgreSQL named `nima_test`.
- The full gate: `just check` and `just audit` (Linux or the project container).
- Real data: the read-only measurement census `uv run python -m scripts.semantic_census --top 20`
  and the link census `uv run python -m scripts.diavgeia_link_census --top 5` against a database you own.

## Keeping it honest

A merged change that adds evidence updates its row in the same change, with a link. A claim without
evidence is removed, not softened. The gate statuses change only when the contract's own proof for
that gate exists; rubric points may move on judgement but never a gate to Passed.
