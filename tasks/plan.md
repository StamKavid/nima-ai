# Delivery plan

Live work only, checked against `main` on 2026-12-26. No release gate is Passed and no metric is
certified, so the evidence steps decide when v1.0 is real. Next steps for the first table are in
[todo.md](todo.md). Finished work and the earlier plan are in [history](../docs/history/README.md).
Principles: [product](../docs/PRODUCT.md), [design](../docs/DESIGN.md),
[security](../docs/SECURITY.md).

## Now

| ID | Work | Who | Done when |
|---|---|---|---|
| E1 | Hand-check the [50-record sample](../docs/verification/two-source-review-sample.md) | Owner or another reviewer | Every row has an outcome and each difference is explained |
| E2 | Run [KIMDIS for seven days in a row](../docs/sources/kimdis-refresh.md#finite-observation-pilot), on one installed version from start to finish, and keep the original archives | Owner runs, agent prepares | Seven consecutive cycles are recorded |
| B1 | Check [bid drafting](../docs/specs/SPEC-bid-drafting.md) on tenders its rules have not seen | Agent prepares, owner or another reviewer marks | Every required document is marked and the misses are counted |
| M1 | Settle the other two Dependabot updates, `coverage` (#254) and `markdown` (#255) | Agent, owner merges | Both are merged or closed |
| M2 | [Protect `main`](../docs/repository-settings.md#maindev-protection-prepared-not-enforced): require the CI checks and block force pushes | Owner (needs admin access) | GitHub reports rules that apply to `main` |

## Next

| ID | Work | Waits for | Done when |
|---|---|---|---|
| E4 | [Record certification](../docs/verification/readout-certification.md) for the metrics the first user needs | E1 and the owner's signature | Catalogue entries carry a dated reconciliation |
| E5 | Show participants which suppliers are companies. Every number is [hidden by default](../docs/decisions/0013-source-route-and-participant-view.md) | The owner's rule for recognising a company | Confirmed companies are listed for the first session, and no sole trader's number is shown |
| E6 | [Watch one bids lead](../docs/product/buyer-evidence-task-protocol.md) work on one buyer and one CPV, against their usual method | Someone willing to take part; E5 if they see real data | Notes record time, errors and what they would do next |
| M3 | Meet the [recovery targets](../docs/operations/backup-restore.md#recovery-targets) of one day's data loss and one day's downtime, and agree how long to keep data | An intended host; the owner's decision on retention | Backups run at least daily, a timed restore on the intended host meets both targets, and retention is written down |
| M4 | Confirm that migration 0013 is on the private pilot database | The owner to check | The schema version is recorded, or the migration is applied |
| M5 | Bring the authenticated GEMI archives into private storage, import them and compare them with the [819 eligible tax numbers](../docs/verification/retained-gemi-coverage.md) | E4 | Matches, conflicts and gaps are counted, and a restore covers the GEMI evidence |
| E7 | Choose the next build, such as company search and profiles | E6 | One scoped spec is approved |
| A6 | Decide whether CI keeps testing the paused egress work | The owner's approval, because [ADR-0005](../docs/decisions/0005-market-intelligence-foundation.md) says to keep those checks | The decision is recorded |

M5 is also the first chance to see how GEMI responds to the new User-Agent from #283, if a live lookup is needed.

## Parked, with the reason to reopen

| Work | Reopen when |
|---|---|
| [Remote egress](../docs/sources/remote-worker-egress-pilot.md), RP3 to RP9 | A concrete source needs a protected worker (ADR-0005) |
| [Real-company evidence audit](../docs/graph/company-evidence-pilot.md), PE2 to PE6 | E7 picks it, and the company, archives and reviewer are named |
| Saved acceptance history for U1 to U4 (only citations have it) | Someone needs that history for a metric |
| Re-checking older KIMDIS dates for late corrections | E2 shows records changing after the days it re-checks |
| [KAD company-activity codes](../docs/sources/kad-reference.md) | Reuse terms and the source format are settled |
| Greek language model evaluation | After v1.0, with reviewed tasks to test on |
| More KIMDIS buyers, or another Diavgeia body | The owner names them and approves the capture |
| Live GEMI rate-limit (429) case | It happens during approved GEMI work |
| Hosted private pilot, UI redesign and connections graph | E6 shows they are needed |

Task details for the parked RP and PE work are in the
[archived tasks](../docs/history/todo-2026-12.md).

The remaining release proof, such as three analysts, performance limits and a clean-host
rehearsal, is tracked in the [release scorecard](../docs/roadmap/release-scorecard.md).

## Keeping this file short

When an item is finished, remove its row in the same change that records the evidence. Delivered
detail belongs in the pull request, the verification record or `docs/history/`.
