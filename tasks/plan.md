# Delivery plan

## Next steps · confirmed by the owner 2026-12-25

The owner accepted the proposed plan and put the architecture review's findings first.
No release gate is Passed and no metric is certified, so the evidence steps still decide
when v1.0 is real. Principles: [product](../docs/PRODUCT.md),
[design](../docs/DESIGN.md), [security](../docs/SECURITY.md).

### Architecture first

| Order | Finding | State |
|---|---|---|
| A1 | One data-fitness path instead of five copies ([ADR-0009](../docs/decisions/0009-shared-data-fitness-path.md)) | Delivered in #282. It also fixed a wrong policy hash printed by `assess-buyer` |
| A2 | One bounded HTTP exchange instead of three copies ([ADR-0007 amendment](../docs/decisions/0007-source-adapter-boundary.md#amendment-2026-12-25)) | Delivered in #283. Every source now sees the same User-Agent |
| A3 | One place that closes and shapes the analytics readouts ([ADR-0010](../docs/decisions/0010-shared-readout-verification.md)) | Delivered in #284 |
| A4 | The private publisher is a leaf module, no longer inside `identity` ([ADR-0011](../docs/decisions/0011-publisher-leaf-module.md)) | Delivered in #285 |
| A5 | One home for the refresh rules, then no package cycle ([ADR-0012](../docs/decisions/0012-refresh-rules-and-package-cycle.md)) | First of two PRs implemented, awaiting merge. Second: move collection and resume out of `ingestion` |
| A6 | The CI job for the paused egress work | Not started. It conflicts with a recorded decision, so it needs its own owner approval |

### Evidence, in parallel

| Order | Step | Who | Done when |
|---|---|---|---|
| E0 | Dependency audit | Agent | Done: `filelock` upgraded, dated `orjson` exception in `CONSTRAINTS.md`. Exit: Prefect 3.9.9 with FastAPI 0.165, review by 2027-01-25 |
| E1 | Hand-check the prepared [50-record sample](../docs/verification/two-source-review-sample.md) | Owner or another reviewer | Every row has an outcome and each difference is explained |
| E2 | Start a fresh seven-day [scheduled KIMDIS run](../docs/sources/kimdis-refresh.md#finite-observation-pilot); the earlier one is assumed to have stopped after 2026-12-04 | Owner runs, agent prepares | Seven consecutive cycles are recorded |
| E3 | Archive delivered sections of this file and `todo.md` under `docs/history/`, keeping every open item | Agent | An agent can read all active work in a few minutes |
| E4 | Record certification for the metrics the first user needs | Owner signs, agent records | Catalogue entries carry a dated reconciliation |
| E5 | Mask sole traders' tax numbers, after deciding how to recognise one | Owner decides, agent implements | No sole trader's number appears in a report shown to anyone else |
| E6 | Observe one bids lead on one buyer and one CPV, against their usual method | Owner recruits, agent prepares | Notes record time, errors and what they would do next |
| E7 | Choose the next build from what E6 shows. GEMI waits until after E4 | Owner | One scoped spec is approved |

**Owner direction · 2026-12-04.** Resume with the data foundation in the
[product roadmap](../docs/roadmap/v1.0.md). First verify the offline Prefect
preflight and prepare the [scheduled KIMDIS observation](../docs/sources/kimdis-refresh.md#verify-the-first-scheduled-cycle).
Then complete the agreed KIMDIS, Diavgeia and GEMI source gates before
certifying analytics. The earlier plans below record their original scope.

## Delivered implementation: local buyer dossier API and browser journey

The [first serving contract](../docs/specs/SPEC-buyer-dossier-api.md) uses the
existing private buyer evidence-view configuration and restricted reader.
Prepare one verified snapshot before bind, then serve a versioned response and
digest-addressed original downloads from memory. Verify readout parity, archive
refusal, loopback-only CLI behavior and dependency checks using isolated
fixtures. #260, #262, #263 and #270 are on main. Private hosted access and
independent analyst UAT remain open.

## Active: bounded KIMDIS refresh observation

The seven-day profile is opt-in on a fresh, paused one-buyer policy. Its
first tick is the day after the coverage start. On each of the next seven
Athens business dates, it rechecks the previous dates from coverage start
through yesterday. A delayed tick from an earlier day cannot send requests.

1. Persist the profile with its policy and pin two pages and one attempt per
   page in each derived request. Reuse the workflow attempt counters and
   source lease to enforce two attempts per child and 56 per policy.
2. Run children serially inside the scheduled coordinator. Require the explicit
   KIMDIS proxy in the collector and disable inherited routes and redirect
   following. Refuse attempts on the wrong date and any repeat execution of
   incomplete collection. Pause on failure and at the end of day seven.
3. Verify budget, failed proxy, interruption, missed dates, last day and
   ordinary policy compatibility with offline fixtures and PostgreSQL.
   Verify the configured route on the WSL host before approved activation.

## Delivered: exact-ADA citation admission, offline checkpoint

After the verified #251 merge at `fcdb5c1`, admit the exact lookup tuple into
citation readout and verify root evidence against the existing archive. Select
versioned acceptance and journal identities by capture profile. Rebuild the
lookup adapter from the immutable run query during offline archive replay.
Verify native citation resolution, archive replay, historical policy parity and
journal reuse before preparing a separate one-request live scope.

## Delivered: exact-ADA source integration (#251)

Owner continuation after #250 authorizes the proposed exact-ADA contract and this
bounded implementation. #250 is verified on main `fae9ac0`, identical tested
`dc56c74` tree; all three hosted jobs passed, downloaded reports: 5,617 / 95.63%.
Its local full gate hit ENOSPC, not a pass; cleanup and 48 targeted native/guard
checks plus lint/types/build/security/audit passed. No decision data was fetched.

DA1: test-first, add a distinct single-commitment lookup query/adapter and registry
entry. Reuse existing ADA URL validation and commitment record normalization;
return real root JSON pointers and exact source hashes, never an invented search
archive. Frame one explicit target only. Reject wrong IDs and quarantine unsupported
record fields/types with fixed reasons. Preserve all search behaviour and versions.
DA2: prove mocked collection, native persistence/idempotency, exact original hashes,
registry reconstruction, offline replay/relocation/missing-evidence refusal and
continued rejection by closed analytic profiles. Reuse the current engine unchanged.
DA3: review meaningful mutations, full gates/audit, wheel resources and exact-head
hosted reports; deliver one focused PR. Watch workspace headroom and remove only
owned disposable fixtures after preserving logs. No live request, new command,
policy admission, migration, dependency or source schedule in this checkpoint.

Next checkpoint: separately review citation-profile evolution before admitting
lookup runs to analytics/acceptance. Existing historical sidecars must keep their
original policy. The full exact-ADA contract is not complete at DA3; only after
those boundaries are implemented/reviewed may a new exact-target/route live plan
be authorized. The earlier three-window proposal stays on hold.

## Active: backend validation after the provisional U3 review

Owner direction, 2026-11-29: backend functionality first, substantial UI/UX
redesign later, including a Graphify-inspired relationship view. Record the
[product boundary](../docs/product/backend-first-and-relationship-exploration.md)
without adopting a graph library/service or starting UI implementation.
#249 is verified on main `d8b47da`, identical tested `617d6c2` tree. Full local:
5,617 / 95.65%; all three exact-head hosted jobs passed in run 46239205396;
downloaded reports verified: 5,617 / 95.63%, no failures/errors/skips. U3 is reviewed
provisionally, not certified; human reconciliation and analyst observation stay open.

N1: reconcile current roadmap, scorecard and completed tasks with those merged
facts; keep the substantial UI redesign and graph exploration as later consumers.
N2: prepare the existing bounded two-source runner in a fresh private directory,
verify retained originals and offline scope/route/approval/stop guards, and state
one concrete new source allowance. No new collector or infrastructure. The prior
HTTP-503 allowance stays closed. [Preparation](../docs/verification/citation-retry-readiness.md)
is complete with zero source requests. The owner requested the official API
reference before deciding; the earlier window proposal is on hold. Rechecked
reference bytes match the previous review and document exact-ADA metadata lookup.
N3: first specify/test the focused exact-ADA metadata path; current window adapters
do not implement it. Then obtain a new exact-target/endpoint/cap/route approval.
Only after approval, execute once, preserve every response, close the
allowance and use existing native citation/acceptance/history/restore paths for
any admitted data. Independently reconcile raw ADA fields and retain any failure
or limited verdict. No widening, direct fallback, inferred identity or certification.

Checkpoint: actual source result plus reproducible evidence on both sides, or an
explicit limited/failure result. This is independent of the owner's still-open
real-source hand tally. No new service, schema, model, UI or daily activation.

## Delivered: owner-approved U3 reviewed registration — #249

On 2026-11-29 the owner approved the six U3 definition points and the four-record
example: “Yes I approve for now till testing with real examples”. Record this as
a provisional definition review, not certification or a human real-data tally.
#248 is verified on main `71bbc04`, identical reviewed `f9816bb` tree; exact-head
hosted proof: 5,611 / 95.63%, no failures/errors/skips. Compatibility CP1–CP4 is
delivered, as is the readability correction and its owner UAT.

R1: add a second compiled immutable reviewed profile and its dated catalogue
review record. Retain the original legacy resource/hash unchanged. The new U3
policy snapshot is version 1.1.0 with only the U3 definition pin and policy version
changed; global acceptance 1.0.0 and all other use profiles remain unchanged.
R2: select exact known pairs by definition hash, with resource isolation: a damaged
reviewed asset must not disable the legacy path. Activate reviewed metadata only
for new U3 readouts; existing saved parents resolve to their original profile.
No certificate, arbitrary policy file or runtime profile selector is introduced.
R3: prove numeric/result parity, historical byte preservation, reviewed admission
without an approved insight, closed certified/crossed bindings, and retained real
examples under narrow readers/final wheel. Then full gates/audit/exact-head CI.

Keep version 1 calculation, SQL, source scope and defaults for U1/U2/U4/citations.
The dated review is the human input; all real-record arithmetic generated by an
agent remains engineering evidence. Actual human reconciliation and certification,
positive two-source proof, independent analyst tasks and operations remain open.

## Delivered: historical U3 compatibility — #248

Owner “Yes continue”, 2026-11-29, authorizes the reviewed exact-pair contract in
#247 and its implementation. #246 and #247 now reach main `d98458a`; the reviewed
#246 head is reachable and its tree differs only by #247's four Markdown files.
The owner-reported UI UAT pass is separate from metric/business certification.

Implement sequentially, test-first: CP1 adds a frozen packaged legacy definition,
SQL and acceptance snapshot plus a small immutable resolver in contracts. CP2
passes the resolved legacy profile through the existing readout and acceptance
engine, retaining shared calculations/default APIs and resolving before DB I/O.
CP3 verifies strict membership, old-parent/sidecar parity, active-metadata drift,
original loss, unchanged other-use policy and the entire insight/view chain.
CP4 supplies installed-wheel/retained native proof, mutations, full check/audit
and exact-head hosted evidence. No further planning-approval pause is needed.

Only the legacy draft pair is registered. Keep version 1 calculation/policy rules
in their current shared implementations; new policy algorithms require a retained
versioned engine, not editing these rules. Snapshot metadata is immutable by bytes
and pinned hashes; return fresh decoded copies. Public defaults remain unchanged,
and any caller-supplied internal profile must pass exact compiled membership.
No CLI profile/certification override, connection, query, source request, migration,
dependency or status promotion. Preserve all incomplete human/operational work.

Checkpoints: after CP1 pure resolver/type/architecture proof; after CP2–CP3 focused
native parity and adversarial proof; CP4 review and actual delivery receipts.
Rollback removes the additive profile path and restores current defaults without
rewriting any existing report, sidecar, insight, view, decision or original.

## Delivered: buyer-view readability correction — #246

Owner feedback, 2026-11-29: “everything else looks good”; the owner subsequently
located “Insight status: review required”. This is informal owner feedback, not
metric certification, hash verification or an independent timed analyst study.
#245 is merged at `b6d4880`, with final reviewed `9105def` tree; all three jobs
passed, downloaded hosted proof: 5,553 cases / 95.60%. BV1–BV4 are delivered.

Extend the existing view specification in place. First add focused tests for
lossless, escaped readable selected-record fields and display fallback. Then wire
those inert templates into the existing original panel, retain expandable exact
source and byte downloads, and repeat the current status near the cohort heading.
No new query, dependency, source request, metric, policy or schema. Parse each
unique source page once with numeric tokens preserved as text; use provider pointers
only. Bound nested display depth, fall back visibly to exact source, retain the
16-MiB final export cap, and never use browser HTML evaluation on source strings.

Verify unit/native/browser precision, pointer selection, nested/hostile text,
fallback, keyboard/mobile/CSP and unchanged original downloads; regenerate private
retained exports, then run full gates/audit and open one reviewed PR. No automatic
merge. Existing certification, independent investigator and operations gates remain.

## Active: private buyer-to-evidence view — implementation authorized

The owner's “go with implementation” on 2026-11-28 authorizes the existing
[view spec](../docs/specs/SPEC-buyer-evidence-view.md), its V1–V3 choices and this
bounded implementation sequence. Do not stop for a second planning approval.
#244 is verified on main `bd0e7b3`, identical reviewed `2a80741` tree. All three
jobs in run 46161923229 passed; downloaded reports: 5,471 cases / 95.54%; local
5,471 / 95.52%. Metric review, profile compatibility and release gates stay open.

Dependency direction: analytics CLI → view preparation/export → public insight
preparation → existing acceptance/readout/SQL. View rendering consumes verified
provider bytes; no new query, metric calculation, policy or revision selection.
Use existing strict private request readers, archive recovery and descriptor-based
publication. Static packaged HTML/CSS/JS provide navigation/downloads only.
The unchanged architecture guard caught analytics/dataops/insights coupling and
a preparation/render cycle in the initial placement. Presentation now lives in
`nima.views` over neutral models; root CLI composition injects the command into
analytics routing. The baseline is unchanged; no cycle is accepted or hidden.

Ordered tasks (details in todo):

1. BV1: closed 16-KiB configuration and one/two-entry validation; failing input
   tests first, then the small typed decoder using existing private readers.
2. BV2: fresh verified entry preparation and embedded evidence; enforce aggregate
   limits, exact subject/assessment/raw bytes, one public insight call per entry.
3. Checkpoint A: focused/native verification of provider reuse, budget failures,
   no SQL/source writes, refusal states, retry and missing evidence.
4. BV3: packaged offline presentation and thin analytics CLI. Server-render all
   numbers and witness navigation; JS only switches sections and downloads exact
   bytes. Show draft, fitness and export-verification scope independently.
5. BV4: adversarial browser/keyboard/mobile/download proof, installed-wheel and
   retained-cohort verification, mutations, full gates/audit and exact-head CI.
6. Checkpoint B: implementation review and actual evidence handoff. No human
   task observation, metric certification, hosting or source activation is implied.

Execute sequentially in tested commits; no delegation is required. Each task
stays within its owning files and preserves the incomplete work below. Reuse the
installed Chromium/Playwright verification infrastructure with sandboxing enabled;
browser proof is a separate explicit fixture command, not a skipped pytest test.
No dependency, CI configuration or service is added for this offline view.

Risks: bind every embedded parent to the fresh subject hash; recover original
bytes again after preparation; cap aggregate observations/pages and unique bytes;
escape source text and bind fixed assets through CSP hashes. Never parse source
money or identifiers as browser numbers. Export remains a historical snapshot,
not verification on opening. A failure publishes no partial multi-entry HTML.

Rollback: revert the additive view modules/assets/tests and CLI registration;
there are no migrations or historical-artifact rewrites. Retain already exported
private files as historical evidence, never a fresh verification cache.

## Active: owner-selected product checkpoint — preparation and review

The owner approved the official-source and retained-data verification on
2026-11-28. #243 is verified on main `0ae4e36`, identical reviewed `90d4079`
tree. Complete the [source mapping](../docs/semantics/u3-source-mapping.md) and
[measured field/count checkpoint](../docs/verification/u3-source-semantics.md)
before further definition review. This step uses retained originals only and
changes no metric, profile, source allowance or product-view implementation.

The owner approved the next sequence after #242: prepare the U3 human review,
resolve definition/policy compatibility, deliver one buyer-to-evidence flow,
observe a consenting user, and complete the two-source/operational proofs.
#242 is verified on main `0c03404`, identical reviewed `6bb7e14` tree; all three
exact-head jobs in run 46125074963 passed, downloaded artifact inspected: 5,471 /
95.51% hosted; full local 5,471 / 95.52%. Software delivery is separate from
metric certification and release acceptance.

The [U3 owner packet](../docs/verification/u3-owner-review-packet.md) is prepared
from retained originals with blank human answers and a separate automated key.
Its primary, eligibility and repeat-selection calculations agree independently
with current SQL. The [task protocol](../docs/product/buyer-evidence-task-protocol.md)
is prepared with no participant observations. The first-view specification is the
next concrete review artifact; this is not its implementation plan.

Preserve all incomplete tasks below. Human hand calculations/sign-off cannot be
supplied by an agent or inferred from “continue.” Promotion must preserve old
artifacts through reviewed definition/policy compatibility. Existing source
allowances stay closed; new source attempts, schedule activation, host provisioning,
off-host backup destination and consenting-user observation have separate actual
inputs. No API/UI/AI/graph framework or deployment is added by this preparation.

## Delivered: buyer-participation insight — #242

**Plan status: BI1–BI4/checkpoints A/B approved by the owner's “Begin
implementation” instruction, 2026-11-28.** #241 is merged at `1d8b902`, with the
identical reviewed `7596542` tree. All three exact-head jobs in run 46116369541
passed; artifact digest/JUnit/coverage inspected: 5,375 / 95.49%.
The owner approved [I1–I3](../docs/specs/SPEC-buyer-participation-insight.md).
#240 is verified on main `15ae224`, identical reviewed `55e4c32` tree; all three
exact-head jobs passed in run 46060952509. Downloaded coverage/JUnit proof:
5,375 timed cases, zero failures/errors/skips, 95.49% combined coverage.
This extends the same insight work in place; every unrelated open task below
remains open. Task details and acceptance live in [todo](todo.md).

### Outcome and dependency direction

Build one private deterministic artifact answering the approved captured-buyer
question, or returning an explicit no-answer state. Current draft metrics can
produce only `review_required` or `insufficient_evidence`, never `answered`.
No definition, policy, existing readout or historical artifact changes.

```mermaid
flowchart TD
    CLI[Thin insights CLI] --> I[Buyer-participation preparation/export]
    I --> A[Existing fresh U3 acceptance preparation]
    A --> R[Existing U3 readout and SQL parity]
    R --> D[Restricted PostgreSQL and original archives]
    I --> F[Existing safe subject reader and private publisher]
```

No new database query, connection, source request, migration, framework or generic
insight engine. The existing consumer remains the admission authority. The insight
does not reach into its private helpers, reselect observations or re-evaluate U3.
Dependencies and commands remain those in the approved spec and locked package.

### Bounded interfaces

- `src/nima/insights/buyer_participation.py`: frozen prepared/export results,
  definition/template, strict composition, `prepare_buyer_insight(dsn, request,
  report_path)` and `export_buyer_insight(dsn, request_path, report_path, output_dir)`.
  Keep composition private; no caller-supplied certification/policy override.
- Preparation decodes the private parent through public safe `read_subject`, calls
  `prepare_buyer_acceptance` exactly once, then requires matching parent digest,
  request/cohort bindings and canonical sidecar bytes. Read twice if necessary;
  verify the retained bytes against the fresh result to reject intervening change.
- Compose the three approved states with insufficient-evidence precedence, sorted
  reasons and null answers on refusal. Use the typed fresh assessment as supplied;
  bind the embedded sidecar's canonical hash and copy exact metric/status/profile
  provenance. Unsupported or inconsistent profiles are operational failures.
- For an eligible answer, map every tied supplier row and all selected numerator/
  denominator observations into parent JSON pointers. Use parent counts/shares;
  validate witness membership without a second metric/selection implementation.
  Keep unknown/joint/cancellation context and inherited interpretation limits.
- Export through existing `encode`/`publish` primitives under the inherited limits.
  Use fixed insight error codes with explicit mappings from existing exceptions;
  do not expose paths, SQL, source values or credentials in terminal failures.
- `src/nima/insights/cli.py`: one argparse command; `__main__` only registers and
  delegates it following current command-group conventions. Read the DSN from
  `NIMA_DATABASE_URL`; stdout carries the export status/digest or fixed failure,
  stderr carries bounded structured stage events. Exits follow the approved spec.

### Ordered build and checkpoints

1. **BI1 — composition contract:** hand-labelled fixtures first; implement the
   small private composer, definition/hash and frozen results. Prove state
   precedence, exact ties/overlap and witness pointers before adding I/O.
2. **BI2 — verified export:** wire the public preparation/export functions to the
   existing consumer and publisher. Deliver the library path for actual admitted
   draft/limited data with no new verification cache, SQL or source transport.
3. **Checkpoint A (BI1–BI2):** focused unit/native tests, strict types and build;
   independently inspect output/witnesses and all operational-error paths before
   adding a CLI. No placeholder success path or certification bypass.
4. **BI3 — CLI:** add the thin command and help, exit/status tests and usage docs.
5. **BI4 — integration and delivery proof:** restricted-role/installed-wheel,
   mutation, retained-evidence, retry and relocated-archive checks; full gates,
   reviewed documentation and all three exact-head hosted jobs.
6. **Checkpoint B:** deliver the implemented contract for owner review. Other
   insight families, policy promotion, certification and R6 remain separate.

Execution is sequential. This plan requests no delegation or parallel agents.
Within a task, write a failing focused test, implement the smallest complete case,
run it, then expand. Do not exceed about 100 lines without a test run. Each task
gets a tested commit; delivery bookkeeping does not replace behavior proof.

### Positive-path proof without metric promotion

Production always enters through the current freshly verified U3 consumer, which
admits only its pinned draft definition. Test the future `answered` composition
using clearly fictional, internally consistent certified/profile fixtures at the
private composition boundary. Those fixtures establish template/witness/gate
behavior, not real certification or supported live admission. The production
entry point must reject a forged certified parent or unsupported profile.

Do not add a profile registry, configurable certificate, injection argument,
environment switch or future-policy hash to make a positive test pass. Actual
certified end-to-end admission stays unproven until the separate human review and
compatible policy evolution. Preserve this limitation in the delivery record.

### Verification and risks

Use existing pytest/native PostgreSQL 17 patterns and the no-HTTP fixture. Focused
commands and likely file sets are per task in `todo.md`. Final implementation
commands: `just check` and `just audit`, plus installed-wheel/private native proof.
Require 100% new-module line/branch coverage, meaningful rejected/restored
gate/witness mutations and the unchanged ≥90% project floor. Inspect downloaded
JUnit timings/counts and coverage, not only hosted check conclusions.

| Risk | Mitigation / evidence |
|---|---|
| Ready data misrepresented as certified | Genuine draft-ready fixture refuses; production forged-status/profile tests fail; no mutable certification flag |
| Ties or joint participation inflate totals | Hand-computed 2/3 tie over three records/four participations; all witnesses and denominator pointers checked |
| Wrong observation becomes a citation | Sparse/older/after-cutoff/wrong-buyer cases; pointer membership checked against selected parent records |
| Report changes between reads or original disappears | Retained-byte/fresh-digest equality; current-original verification on every export; no new artifact on failure |
| Extra SQL/source calls or writes creep in | Count the one consumer call and its existing two connections; forbid HTTP and compare database/archive state |
| Positive fixture is mistaken for certification | Label fixture-only proof and document the unproven production certified path explicitly |

Rollback is removal/revert of additive insight files and the small CLI delegation;
no database migration or stored evidence rewrite. Retain already published private
artifacts as historical outputs; never serve them as a fresh verification result.

BI1–BI3 and the focused/native/mutation/installed-wheel parts of BI4 are complete
in the candidate. [Verification](../docs/verification/buyer-participation-insight.md)
records the observed results. **Next gate: full delivery proof and owner review
of the implementation.** This plan changes no source allowance; use existing
private captures only. Certification, positive two-source reconciliation, analyst
task observation, remaining history/operations and release acceptance stay open.

## Delivered: approved two-source pilot — actual source-failure verdict

#238 is owner-merged at `d1188e8`, identical reviewed `6d98c67` tree. All three
jobs passed in run 46021474302: 5,375 timed cases, zero failures/errors/skips,
95.49% hosted coverage; downloaded artifact digest and both XMLs verified.

PC1 (small): reuse the complete retained 1,118-record KIMDIS capture, including
its four explicit references, and select the three previously documented Diavgeia
commitment windows. Verify retained originals and current normalization; validate
exact fresh query payloads with existing adapters. Preserve historical observation
times, convenience selection and target expectations; no current match is assumed.

PC2 (small, PC1): prepare a private collector using the existing engine/adapters
and explicit managed-cloud proxy. Budget proposal: three total HTTP requests,
one attempt/page, one page per Diavgeia window; no fresh KIMDIS request. Enforce
a persistent global ceiling, 20 requests/minute, 120 seconds
per query, no redirects/direct fallback, no database/API credentials, archive first
and stop the whole pilot on first failure/incomplete run. Offline scope, quota,
proxy-failure and missing/fresh-approval tests precede any request. This is not
a verified isolated-worker/VPN/anonymity claim.

PC3 (fresh explicit budget/route authority, PC2): execute the three exact queries
once; preserve actual receipts and stop on completion/failure. Historical counts
or targets are expectations, not success criteria to pursue with more requests.

PC4 (PC3): reconstruct actual evidence into owned PostgreSQL 17 only; run existing
source-citations, acceptance and citation-history paths with narrow roles. Reconcile
raw target IDs/types/statuses and edge/counter grains independently; preserve
unknowns, source stages and every original. Verify retry/invariance and native
restore with relocated archives. Report actual unresolved/limited/blocked outcomes;
do not infer company identity, paid spending or current freshness. No new schema,
application feature, model, schedule, certification, release or automatic merge.

Checkpoint: deliver the actual source-failure/readout/history verdict with independent
reconciliation and restore proof. The positive-pair gate remains open. No more
government requests from this execution; keep human and operations gaps open.

PC1/PC2 observed: all three payloads validate through the existing adapters. The
private runner and approval packet are prepared at
`/workspace/work/nima-citation-pilot-20261127/APPROVAL.private.md`. Offline checks
prove the global fourth/per-query excess refusal, exact request and header scope,
all three proxy-failure paths without direct fallback, fresh-plan approval binding,
and actual main's pre-network missing-approval refusal. Controlled temporary
simulations prove stopping on failure/partial/quarantine; they are not source
evidence. Proxy/CA fingerprints matched the prior route. At preparation, there
were zero government requests and no new authority, attempt ledger or archive.

The initial five-request proposal was narrowed after checking the citation reader's
actual limits: 5,000 observations/500 pages, unlike the smaller metric-readout
boundary. All 24 retained KIMDIS attempt bodies verify (one old 429 is retained,
not retried); all 1,118 records normalize with zero quarantine and about 1.35 MB
of normalized JSON before SQL overhead. Reusing the complete historical run saves
two proposed KIMDIS calls. The earlier five-request approval question was an upper
bound; execution was narrowed to the three Diavgeia queries. Superseded
unexecuted preparation is retained privately; no original evidence is rewritten.

Owner approved the narrowed three-request scope on 2026-11-27 (Europe/Athens).
PC3's first HTTP response was 503; body archived, whole pilot stopped. Only one
request was used; the other two queries were not sent and the allowance is closed.
PC4 reconstructed 1,118 retained KIMDIS records plus the actual failed Diavgeia run.
Readout: four unresolved citations, partial capture; existing policy fitness limited
with partial/unresolved/cancelled warnings, not ready or a positive match. Four
reported cancelled records are separate from the four citing records. Independent
1,118 content digests/reference fields and all 25 attempt-body hashes reconcile.
Journal assessed/limited, retry/inspection and native report/sidecar/history restore
pass; source/processing rows and originals preserved. Scratch resources removed,
owned instance stopped. Final delivery gates belong on the PR; no policy change.

## Delivered: approved same-query observed-change pilot

#237 is owner-merged at `7e0586e`, identical reviewed `213e7b5` tree. All three
jobs passed in run 46008277708: 5,375 timed cases, zero failures/errors/skips,
95.49% hosted coverage, downloaded artifact verified. Human review is still open.

UC1 (small): inspect retained capture identities/query/completeness without source
requests; copies of one run are not independent captures. Verify original hashes
before selecting an earlier capture. Acceptance: explicit same-query-pair verdict.

UC2 (small, UC1): prepare one later capture of the exact supported buyer/day query,
using existing guarded proxy collection, new private archive/budget and no database
credentials. Maximum two pages/requests, one attempt/page, 120 seconds. Offline
scope/budget/no-direct-fallback tests and missing-approval refusal must pass. Do
not execute or reuse the old approval. Acceptance: concrete private proposal and
guarded ready-to-run command with zero government requests during preparation.

UC3 (UC2, explicit fresh capture authority): collect once, then restore the trusted
earlier dump into an owned PostgreSQL 17 scratch database. Preserve actual earlier/
later observation times and disclose new processing times. Use existing U4 readout
and acceptance, independently compare source-ID/hash sets, preserve retries and
prove restore. Zero changes is legitimate; missing is not deletion, and the older
HTTP Date cannot be treated as source freshness. A failed/incomplete/nonlater
capture must abstain. Acceptance: actual scoped U4 outcome and evidence, not a
promise of changed records. No operational migration, source-budget extension,
certification, model, application feature or automatic merge.

Checkpoint: review-ready actual U4 outcome, independent source reconciliation and
native restore proof. Keep earlier incomplete human, cross-source and operations
work. No additional government requests or automatic merge.

UC1/UC2 observed: 31 retained manifest paths, seven distinct runs, 24 copies;
no complete supported same-query candidate pair. Earlier selected page/manifest/
native-dump hashes verified. Existing guarded collection is prepared privately;
offline tests pass and actual driver execution without approval stops before
constructing a client or using a network. Zero government requests. Concrete
scope and command: `/workspace/work/nima-change-pilot-20261127/APPROVAL.private.md`.
The owner subsequently approved the fresh two-request scope on 2026-11-27
(Europe/Athens). UC3 used one request: 16 publications, complete, zero quarantine.
Actual U4 is ready: added 0, changed 9, missing 0, unchanged 7. Independent checks
reconcile 32 record hashes and 160 later-source fields with zero unexplained
discrepancies. All nine content differences are CPV ordering; two also reorder
suppliers. U1–U3 analytics remain unchanged, preserving distinct provenance.
Four reports/four sidecars reproduce after isolated native restore. Scratch SQL
resources removed and owned cluster stopped. All metrics draft; current-source
freshness remains unestablished. Final local/hosted delivery gates belong on PR.

Additional offline source readiness: the older 1,118-record KIMDIS capture retains
23 hash-verified original pages and four explicit Diavgeia target strings. The
loose retained decision probe matches none of them. Candidates are preserved
privately for a later separately scoped two-source pilot; no joined source pair,
current-source observation or positive acceptance is claimed.

## Delivered: approved supported METLEN buyer/day capture

Owner explicitly approved the previously used managed-cloud proxy route for the
prepared two-request capture on 2026-11-27 (Europe/Athens), after #236 merged.
This is not a verified VPN/isolated-worker claim. Direct fallback, redirects,
source scope changes, retries beyond one attempt/page and budget extensions are
excluded. Worker collection receives no database credentials.

CB1: validate unchanged query/proxy/CA fingerprints and record explicit route
approval privately; execute the existing collector, archive first, with two pages/
requests maximum and 120 seconds. Stop on completion/failure. Observed: one HTTP
200 response, one complete page, 16 unique publications, zero quarantine; one
reported target-supplier match and 15 other publications. All buyer/day fields
match the declared query. The unused request slot is not another authorization.

CB2 (CB1): copy frozen originals and reconstruct the supported run into an owned
PostgreSQL 17 scratch database with actual observation times and explicit new
processing times. Run U1 for the declared reported company key; U2/U3 describe the
whole 16-record buyer/day cohort. Preserve these scopes, all unknowns and draft
status. No U4 numeric result or citation join without its required second capture.

CB3 (CB2): independently compare raw fields/memberships/CPV cells/denominators,
record exact per-use fitness and provenance, verify repeat bytes and unchanged
source tables. Preserve a trusted native dump and prove isolated restore with
relocated archive bindings; never modify an operational database or original.

CB4 (CB3): publish scoped aggregate findings and update the current roadmap,
separating a real supported company-key path from national coverage, legal identity,
certification and analyst usefulness. Keep source data, credentials and full proofs
private. Existing application/dependency/test/CI code remains unchanged; use the
verified local baseline plus document/security checks and exact-head hosted gates.

Checkpoint: evidence-backed supported company-key readout and reviewable handoff.
No further government requests, new libraries, source-parser/schema changes,
schedules, application deployment or automatic merge.

Observed CB2/CB3: U1/U2/U3 ready within their declared scopes; 160 independent
field checks, zero unexplained differences and three byte-identical restored
reports. The target publication overlaps the older archive; no distinct-record
inflation or U4 comparison. HTTP Date precedes observation; freshness remains
unknown. All metrics draft. Scratch databases/roles removed, owned cluster stopped.
Private pack preserves originals, requests, dump, proofs and hash inventory;
CB4's final local/hosted delivery evidence belongs on the PR.

## Delivered: retained real-cohort validation

#236 is owner-merged at `57ffdf9`, identical reviewed `3733d76` tree. All three
PR jobs passed in run 45971023612; 5,375 cases / 95.46% hosted coverage, clean
security/audit and downloaded coverage/timing archive verified. Its private real-data
checks are separate from CI fixtures; no metric certification was claimed.

Owner continued after verified #235 delivery on 2026-11-27 (Europe/Athens).
Use preserved real bytes and existing commands first. No application feature,
new source request, operational migration, schedule, model promotion or contact
with analysts is authorized by this slice. Keep all source values/private proof
outside Git; public notes contain scoped aggregate findings only.

CO1 (small): inventory retained originals, manifests, SQL backup and private
configuration without exposing credentials. Classify independent captures versus
backup copies, supported source/query profiles and real missing case coverage.
Verify the #235 merge/tree and update its delivery status without discarding
older open tasks. Acceptance: evidence inventory and an executable offline plan.

CO2 (medium, CO1): restore the trusted pilot dump into a newly created owned
PostgreSQL 17 database, migrate that copy explicitly, relocate archive bindings
and run the existing U1-U4 readouts and acceptance consumers with a restricted
reader. Independently reconcile raw-record counts/membership/denominators.
Acceptance: preserved input/dump hashes, exact report retry bytes, actual fitness
states and unchanged source SQL; U4 abstention remains honest.

CO3 (small, CO1): inspect the preserved nine-record METLEN capture as a separate
commercial-company case. Verify raw/manifest integrity and current normalization;
measure reported buyer/sector/date/amount/reference coverage from raw records.
Do not manufacture an SQL ledger, observations, linked Diavgeia targets or legal
identity to fill a gap. Acceptance: an explicit usable/blocked boundary with evidence.

CO4 (small, CO2/CO3): publish a concise verification verdict and update the active
roadmap from observed evidence, separating automated source checks, missing
positive/two-source/change cases, human reconciliation and analyst tasks. Prepare
the smallest concrete next capture/review action if missing inputs block a gate.
Acceptance: reviewable PR, private evidence handoff and no certification/release claim.

Re-use verified unchanged application gates where applicable; check new documents,
secrets and exact-head hosted CI. No new tests that merely mirror documentation.
This checkpoint ends at an evidence-backed real-cohort verdict and next action.

## Delivered: approved citation acceptance history

#235 is owner-merged at `65887b9`; reviewed `ff2ea60` is reachable with identical
`6134b80272cd422e471baf4c77149b0791699d8a` tree. All three PR jobs passed in run
45963960528. Local: 5,375 / 95.50%; hosted: 5,375 / 95.46%; 100% new-module
line/branch, 26 rejected/restored mutations, clean audit and installed-wheel proof.
Coverage/timing ZIP SHA-256 and all 5,375 zero-failure/error/skip cases verified.

Owner approved G1–G3 including schema/implementation on 2026-11-26; work
resumed 2026-11-27 (Europe/Athens). #234 is merged at `62d03e1`; reviewed
`3bd1cca` reaches main with identical `62c13a4c82a5a72654cd25a9444932485cb188c4`
tree. Preserve earlier incomplete work. Deliver a new PR to main; no agent merge.

Dependency direction: CLI → citation recorder → public citation preparation;
recorder → journal adapter → pure history identities. No adapter imports CLI or
source connectors. The existing access registry supplies operator role profiles;
SQL runtime guards enforce the same narrow journal capabilities without cycles.

H1 (small): failing pure identity/state/body-binding tests; add immutable intent,
outcome and record codecs. Test canonical order/bounds, recorded-profile survival,
refusal-versus-fitness and malformed/tampered sidecar bindings. Two source/test files.
H2a (medium, H1): failing owned SQL tests; add migration 0015 only, register it and
classify two immutable evidence tables. Prove built-in body hash, composite FK,
DB stamping, append-only/TRUNCATE and old migration/history compatibility.
H2b (medium, H2a): new dedicated reader/writer profiles and journal adapter;
explicit role ceilings, session locking, committed intent, terminal transaction,
read-only inspection, concurrent busy and completed/pending identity behavior.
H3a (medium, H2b): failing native recorder tests, then reuse existing preparation
once; commit actual assessment or closed refusal, preserve source/parent bytes,
keep completed-ID reuse historical and fresh-ID checks real. No filesystem output.
H3b (medium, H3a): CLI/read-only inspection and process/crash/concurrency tests;
fixed codes, limited JSON, source/journal separation and refusal-versus-fitness.
H4 (medium, all): cheap gates, 100% new line/branch, restored behavior mutations,
full check/audit, isolated-wheel/migration/native proof and every exact-head hosted
job. Hold source stable; overlap local/hosted gates, final results on delivery PR.

Risks: uncommitted intent at crash; cached output passed off as new evidence;
refusal fabricated as blocked fitness; version constants stranding old records;
JSONB text growth; journal privilege spillover. Exercise actual transactions,
process death, historical codecs, size edges and native role excess checks.
Checkpoint ends at review-ready first citation-history PR; then revisit actual
cohort proof. U1–U4 history adapters, certification and release remain separate.

## Delivered: approved U4 observed-change acceptance consumer

#233 is merged at `2f78f37`; reviewed `47d3e47` reaches main with identical
`2bfb14c3f0a0db488e98b9bf1a43537f1191a349` tree. All three exact-head PR jobs
passed in run 45878258204. Local: 5,193 / 95.38%; hosted: 5,193 / 95.36%;
228 focused cases / 100% changed-module line/branch and 25 rejected/restored
mutations. Audit, both-path isolated-wheel/native and independent old-byte proofs
pass; coverage/JUnit artifact hash and all 5,193 timed cases were inspected.
The completed scope follows as history; no real-cohort acceptance is claimed.

Owner approved F1–F3, including implementation, on 2026-11-26 (Europe/Athens).
Extend the approved #233 contract branch into its implementation PR against main;
no prerequisite merge is claimed. Preserve all earlier incomplete work below.

Dependency direction: DataOps CLI → U4 consumer → existing public preparation
and unchanged pure policy. No new verifier, run-facts query or generic registry.

U4-A (small): failing native compatibility test first, then expose the existing
preparation as a frozen result. Preserve tuples/report bytes and both paths'
two sequential read-only connections. Files: producer and preparation tests.

U4-B (medium, depends A): test-first comparable and SQL-only consumer. Validate
six counter grains, capture roles/evidence and category accounting; preserve
missing proof and all reasons on blocked abstention. Files: adapter and focused
mapping/native/failure tests. Checkpoint: actual SQL/original known answers,
no HTTP/writes, explicit scopes, strict producer bindings and exact retries.

U4-C (medium, depends B): extend CLI and native refusal/relocation/publication
proof. Files: existing two CLIs plus CLI/native/crash tests. Prove SQL closed
at publication, all decisions, missing originals after positive publication,
SQL-only refusal without archive reads and real SIGKILL/SIGINT recovery.

U4-D (medium, depends A–C): cheap lint/types/security; 100% new line/branch,
meaningful restored mutations, old bytes/semantic/policy pins, full check/audit,
installed-wheel/native proof and all exact-head hosted jobs. Add runbook/proof
and status. Hold source stable during verification; overlap local/hosted gates
and record late results on the PR without repeating unchanged full tests.

Risks: inventing zeros for abstention; counting both capture occurrences as
records; counting ambiguity twice; inferring deletion; inventing run profiles;
using observation rather than page clock; cached verification. Mitigate with
hand-calculated native/controlled frames and independent failure mutations.
End checkpoint: review-ready U4 consumer PR. History, certification and actual
cohort/investigator proof remain open; no source activation or automatic merge.

## Delivered: CI runtime headroom and timing evidence

#232 is merged at `003680b`; reviewed `967d7ef` reaches main with identical
tree `22146c8a4e2678127ec7f5fc39973770ddb0a976`. All three exact-head PR jobs
passed in run 45867107317. Local check: 5,049 / 95.32%; hosted: 5,049 / 95.31%.
Audit passed; downloaded coverage/JUnit artifact SHA-256 and all 5,049 timed
cases were verified. Quality elapsed 19m52s under the new 30-minute bound.
Post-merge run 45871703704 was still in progress when delivery was checked.
The completed maintenance scope follows; no runtime speedup is claimed.

Owner continued after the U3 delivery and runtime-headroom finding. This is a
CI reliability change, with no new application feature or speedup claim.

1. Compare completed exact-tree PR/main job and test timings; preserve the
   measurements and uncertainty in the [verification note](../docs/verification/ci-runtime-headroom.md).
2. Keep `just check`, all three jobs, PostgreSQL isolation and the 90% coverage
   floor intact. Increase only the quality job bound from 20 to 30 minutes;
   collect slow setup/call/teardown durations and JUnit timings using pytest.
   Extend the existing seven-day coverage artifact with the timing XML.
3. Validate workflow syntax/options and unchanged gate composition; run full
   `just check`/`just audit` and require all exact-head hosted jobs. Keep the
   candidate stable; record late results on the PR. Do not claim faster tests.

End checkpoint: review-ready CI PR with timing evidence. Use actual phase timings
for the next performance decision; then return to U4 acceptance. Do not add
sharding, reuse test databases, disable durability or change application code.
Preserve all incomplete roadmap work below.

## Delivered V1-08: approved U3 acceptance consumer

#231 is merged at `d81f89b`; reviewed `c390c2a` is reachable from main with
an identical tree. All three PR jobs passed in run 45861771247 and all three
post-merge jobs passed in run 45863343061. Local proof: 5,049 tests / 95.32%,
236 focused cases / 100% changed-module line/branch, 28 rejected mutations,
clean audit and isolated-wheel/native/baseline-byte proof.
The completed approved scope follows; U4/history/actual cohort proof remain open.

The [buyer-concentration acceptance contract](../docs/specs/SPEC-buyer-acceptance-readout.md)
was approved under E1–E3 on 2026-11-26 (Europe/Athens), including implementation.
#230 is merged at `0665eb7`; reviewed `ff5f6b5` is reachable with an identical
tree. Deliver a new PR to main, without an agent merge or source activation.
Preserve all earlier incomplete work. U4/history/actual cohort proof stay open.

Dependency direction: existing buyer preparation → bounded acceptance consumer →
DataOps CLI. The consumer uses the existing public shared selector once for
cohort coverage; it never re-runs the per-buyer metric or source verification.

U3-A: failing native preparation/API compatibility test, then expose the existing
sequence as a frozen result. Preserve old tuple/report bytes and errors; one
cohort read and the same two sequential read-only connections. Files: producer
and preparation tests (small). Verify against actual owned originals and SQL.

U3-B: test-first fourteen-counter consumer, sparse evidence and exact typed
selection/supplier/share accounting. Begin with native and hand-computed answers;
validate hash/shape/run/page/request/metric/policy bindings before publication.
Files: adapter plus mapping/sample/failure tests (medium), depends on U3-A.

U3-C: CLI and native refusal/retry/relocation/publication proof. Use restricted
readers and actual originals, no source HTTP/writes, re-verification on every
retry and both SQL connections closed at publication. Files: existing CLI modules
and focused CLI/native/crash tests (medium), depends on U3-A/B.

U3-D: cheap lint/types/security first, 100% new line/branch coverage, meaningful
behavior mutations with restoration, unchanged legacy/semantic/SQL/ODCS/policy
pins, full check/audit and final isolated-wheel/native/pre-change-byte proof.
Publish the stable draft candidate to overlap local/hosted gates; require every
exact-head hosted job before review readiness. Record late results on the PR;
do not repeat the unchanged full suite solely for documentation updates.
Files: runbook/verification and current status/spec records (medium), depends on A/B/C.

Risks: sparse report evidence mistaken for whole coverage; buyer filter applied
before latest revision; partial occurrences mistaken for records; joint supplier
cells inflating cancellations or share denominators; cached success or copied
buyer/tax data. Mitigate through native known answers and independent mutations.
End checkpoint: review-ready U3 consumer PR, not full V1-08 or real-data acceptance.

## Delivered V1-08: approved U2 acceptance consumer

#229 is merged at `c78eb72`; reviewed `5e035d9` is reachable from main with
identical tree `215d8151ec92d8d8b43d5967cfb7672ee685231f`.
All three exact-head PR jobs passed in run 45818830229. Full local proof:
4,882 tests / 95.25%; hosted quality: 4,882 / 95.23%; changed modules have
100% line/branch coverage. Audit, 22 mutations, isolated wheel and independent
pre-change report-byte/tuple parity pass. The completed scope follows as history.

The [CPV/month acceptance contract](../docs/specs/SPEC-cpv-acceptance-readout.md)
was approved under D1–D3 on 2026-11-26 (Europe/Athens), including implementation.
The #229 contract branch was extended into its implementation PR against main;
no agent merge or feature-base delivery was performed. Earlier incomplete
work stays open. U3/U4, durable history and actual source/investigator proof remain open.

Dependency direction: DataOps CLI → U2 consumer → existing public preparation
and unchanged pure acceptance policy. No new verifier or generic adapter framework.

U2-A: failing native known-answer/API compatibility test first, then expose the
existing preparation as a frozen result. Preserve the old tuple API and report
bytes; prove one source-cohort read and the existing two sequential SELECT-only
connections. Files: CPV producer and preparation tests (small).

U2-B: test-first ten-counter adapter, strict fresh producer/request/cohort/typed
bindings and private sidecar publication. Include pre-filter diagnostics,
overlapping CPV/cancellation cells and unknown/ambiguous/empty decisions before
the full gate. Files: adapter and focused mapping/failure/native tests (medium).

U2-C: add command routing and native retry/relocation/refusal/publication tests.
Prove no HTTP or source writes, fresh verification on every retry, private errors
and both SQL sessions closed at publication. Files: existing CLIs and focused
CLI/native/crash tests (medium). Depends on U2-A/B.

U2-D: front-load lint/type/security, then meaningful behavior mutations, 100%
new-code line/branch, unchanged policy/semantic/artifact/ODCS pins, full check/audit,
isolated-wheel/native proof and all exact-head hosted jobs. Hold source stable
during tests; overlap independent local/hosted gates on the draft final candidate.
Record late results on the PR, without another source/doc-only check cycle.
Files: runbook/verification and status/spec records (medium). Depends on U2-A/B/C.

Risks: summing overlapping cells (use typed record decisions); changing diagnostic
scope under filters (use existing pre-filter coverage); inferred zeros/run versions
(return frozen producer facts); duplicate verifier/SQL reads (one additive result);
cached success or copied source detail (fresh byte equality, hash-only selection).
End checkpoint: review-ready U2 consumer PR; V1-08 and real-data acceptance stay open.

## Delivered V1-08: verified U1 acceptance consumer

#228 is merged at `e6f48b4`; reviewed `f843f56` is reachable from main with
an identical tree. All three exact-head PR jobs passed in run 45805461376.
Local proof: 4,739 tests / 95.19% overall, 276 focused cases / 100% new-code
line/branch, 22 rejected mutations, clean audit and isolated-wheel/native proof.
The completed approved implementation scope follows; it is no longer active work.

Owner approved [C1–C3](../docs/specs/SPEC-participation-acceptance-readout.md) on
2026-11-26 (Europe/Athens), including implementation. The owner merged #226 at `fcfa11d` and the #227 contract at `e3839c0`; both
reviewed heads are reachable from main, and their combined tree matches the
previously composed prerequisite tree. Deliver the consumer in a new PR to main.
No agent merge or history rewrite was performed. Preserve all earlier incomplete work below.

Dependency direction: DataOps command → U1 adapter → existing public preparation
and unchanged pure policy. First extract only descriptor-safe subject reading,
lexical paths and fixed errors into a small shared file helper; maintain citation
exception exports/valid behavior and its 8 MiB bound. U1 keeps its 1 MiB bound.
No second verifier, normalizer, SQL snapshot, publisher or adapter registry.

U1-A: failing file-boundary cases first, extract the shared guard and fixed error
base, then run all existing citation cases unchanged. Files: shared helper,
citation adapter and one helper test module. Acceptance: exact byte bounds,
private/stable single-link reads, fixed errors and preserved citation behavior.

U1-B: begin with one actual native SQL known answer and pure counter/privacy
cases; implement the minimum U1 prepare/export path. Extend strict producer and
policy binding checks before full gates. Files: U1 adapter, mapping/sample tests
and failure tests. Acceptance: all eleven counts measured, ambiguity excluded
from the unambiguous denominator, country/list unknowns unioned once per record,
request hash binds the supplier without copying tax ID or source detail.

U1-C: route through the existing acceptance CLI; add native refusal/retry/
relocation and process-publication proofs. Files: two existing CLI modules and
focused CLI/native/crash test modules. Acceptance: one preparation/connection,
no HTTP or source writes, exact closed results, every retry re-verifies, SQL
closed before publication and original/citation artifacts unchanged.

U1-D: cheap lint/type/security before expensive gates; 100% new-code line/branch,
meaningful counter/verification/file-limit mutations, full check/audit, final
built-wheel proof and all exact-head hosted jobs. Keep code stable while tests
or mutations run. Publish the candidate draft to overlap independent local and
hosted verification; record results in its PR and mark review-ready only when
both pass. No extra local full run solely for documentation-status changes.

Risks: false blocked ambiguity (C-only denominator); hidden country uncertainty
(union flags, preserve provider status); copied AFM (hash-only binding); wrong
shared bound (explicit per-call 1/8 MiB); trusting saved success (fresh public
preparation + full byte equality); source-stack growth (no new source engine).
End checkpoint: reviewed U1 acceptance consumer PR, not V1-08 completion.

## Delivered V1-08: verified citation-acceptance readout

Owner merged #223 at `a4eb99d`; tested head `d2d94db` is reachable from main
with an identical tree. All three main CI jobs passed in run 45639919348.
The local gate passed 4,463 tests at 95.03% overall coverage; new policy coverage
is 100%, 22 mutations rejected, audit and installed-wheel proof clean.

Owner approved [B1–B3](../docs/specs/SPEC-citation-acceptance-readout.md) as recommended
on 2026-11-26 (Europe/Athens), including the bounded citation consumer. Execute
sequentially, keeping existing incomplete work below. Durable history, U1–U4
consumers and actual source reconciliation remain open.

Dependency direction: DataOps command → citation adapter → existing public
preparation API and pure acceptance policy. The policy remains stdlib-only;
normalizers, existing artifacts, reader transactions and legacy validation are
not rewritten. The #224 contract is now merged at `39519c2`; deliver this consumer in a new PR
against main after verifying the implementation.

R1 front-loads verified-result mapping. Write failing known answers for all
fourteen counters, strict producer shapes/bindings and current policy metadata.
Build from a fresh public preparation result, never a fixture template or cached
success flag. Exercise source/target ambiguity, shared revoked targets, A→B→A,
unknown/empty lists, cancellation and after-cutoff evidence before full gates.

R2 adds private subject/hash reading, one actual reconstruction, exact byte
comparison, pure evaluation and bounded sidecar publication. Route the new
command through the existing DataOps dispatcher. Native PostgreSQL 17 tests
prove restricted-role/single-snapshot behavior, every required counter, closed
failures, real retry/relocation and no input/SQL writes. Broken proof produces
no assessment; reconstructed subjects can publish any policy decision.

R3 runs cheap lint/type/security first, then 100% new-code line/branch coverage,
targeted mapping/verification/publication mutations, unchanged legacy pins,
process-interruption recovery, full `just check`/`just audit`, installed-wheel
proof and all exact-head hosted jobs. Keep source stable during test/mutation
runs. Deliver a reviewable PR, not a merge or a live data operation.

Risks: double-counting shared targets (edge grain, not distinct target); treating
ambiguity as a chosen version (typed selection, separate counts); omitted counters
becoming zeros (explicit measured values); trusting saved JSON flags (always run
the existing verifier and compare complete bytes); duplicate verification engines
(reuse the public preparation API); late scanner failures (cheap preflight first).

## Delivered V1-08: pure acceptance policy

The following records the approved execution scope; it is no longer active work.

Owner merged #222 at `9273451`; reviewed head `724bb14` is reachable from
`origin/main` with an identical tree. All three exact-head hosted jobs passed in
run 45624593892; 4,314 tests, 100% new-module line/branch coverage and 22 targeted
mutations rejected. The verified V1-07 readout checkpoint is delivered; actual
four-positive reconciliation remains open.

Owner approved [A1–A3](../docs/specs/SPEC-dataset-acceptance.md) as recommended on
2026-11-25, including implementing the pure evaluator first. Execute that bounded
slice under this plan; no second feature or source activation is authorized.
Existing journal constraints require a separate additive contract before durable
general acceptance can be claimed. Preserve the earlier plans and open work below.

Dependency order: existing verified reader/provider facts → typed policy input →
per-use acceptance decision. The policy imports only stdlib; no dependency points
from the policy into analytics, SQL, files or source adapters. Existing readers
remain the owners of physical verification. First scope has no product adapter.

P1 is one working policy path: immutable bindings/checks/aggregate counters,
closed vocabulary and supported-definition/source profiles, then deterministic
per-use required-check decisions. Begin with failing known answers, implement the
minimum and expand with negative cases. Required failure outranks unavailable
proof; a missing required check cannot pass. Partial citation inspection retains
its limitation while partial U1–U4 captures block. Counts have named grains;
only valid partitions reconcile, never overlapping CPV/supplier cell sums.

P2 exercises existing public readers against owned native PostgreSQL 17 fixtures
and original bytes, then passes verified outcomes into the pure policy in tests.
The fixture bridge is not a supported product adapter or a durable attestation.
Prove complete/partial decisions, failed SQL/raw reconciliation, missing proof,
and unchanged SQL/archive state. No private pilot or source request is involved.

P3 first runs the cheap lint/type/security preflight, then verifies 100% new policy line/branch coverage, targeted decision/accounting
mutations, unchanged semantic pins/catalogue and dependency baseline, full
`just check`/`just audit`, installed-wheel contents and all exact-head hosted
jobs. Review and deliver this combined slice by updating #223; do not merge it.
End checkpoint: reviewed pure-policy PR; verified acceptance publication,
additive durable history and real-cohort reconciliation remain separate work.

P1/P2 are implemented in the #223 candidate: 134 pure cases and 15 native SQL
cases pass, new policy has 100% line/branch coverage and 22 mutations are rejected.
Applicable counters must be explicit; missing diagnostics never become zeros.
The ten-run bound follows all existing readout interfaces. [Focused proof](../docs/verification/dataset-acceptance-policy.md).
P3 is delivered in #223, verified on main `a4eb99d`: full quality/package/audit
proof and all three main jobs pass. This completes the first policy checkpoint,
not the V1-08 work package's consumers, durable history or real-data acceptance.

Risks and controls: caller-supplied flags masquerading as evidence (typed internal
input only; SQL integration invokes actual reconcilers); missing checks passing
vacuously (explicit required sets); partial data mistaken for zero activity
(retain provider status and exclusion counts); unreviewed definition changes
(closed pinned profiles and catalogue parity); scope growing into another quality
framework (one module, focused unit/integration tests; no new CLI/schema/library).

## Delivered V1-07: verified two-source readout

Owner approved [J1–J4](../docs/specs/SPEC-cross-source-citations.md) as recommended
on 2026-11-25, including the model/SQL → verified readout → real reconciliation
delivery order. This extends the existing roadmap; preserve all open work below.
Owner merged #221 at `998f798`; its provider head `e5db0d2` is reachable from
`origin/main` and its tree is identical. All three jobs passed in run 45602309764;
4,230 tests locally and hosted, new provider 100% line/branch, unchanged U1–U4.

Implementation order (sequential): C1 pure typed observations, validation and exact
citation classification using the existing latest-observation selector; C2 independent
reference SQL on the same validated input and PostgreSQL 17 parity; C3 mutation,
compatibility, full quality/audit, package and hosted checks. Tests precede each
behavior change. Each task's file boundary and acceptance live in `tasks/todo.md`.

The model keeps source/target ambiguity and unknown/empty lists separate, preserves
type/status and selected-content observation lineage, and never reads SQL, blobs or
network itself. SQL is packaged reference arithmetic, not a new database object.
Use existing normalizer IDs as an explicit closed supported-version contract in
the pure module, as other semantic providers do; a later installed adapter must
not silently change this model's input contract. Leave the lifecycle/U1–U4 bytes alone.

Risks: later revisions accidentally filtered into earlier valid targets (select
first, then classify); same-hash contradictory facts (validate before selection);
Python/SQL collation and lineage disagreement (Unicode and repeated-observation
parity tests); scope growth (end at model/SQL, no CLI or generic graph framework).
The owner requested continuation after merge. Next, sequentially: R1 strict private
two-source request plus the narrow Diavgeia tag in existing archive recovery; R2
bounded ingestion-ledger snapshot and source-adapter reconciliation, including
quarantine accounting and explicit partial capture; R3 model/SQL parity on that
same read-only session, minimal evidence artifact, publication and CLI; R4 full
regressions/mutations, gates/audit, wheel and exact-head hosted CI. Each task stays
within roughly five implementation/test files; deliver the combined vertical readout
as one PR. No projection, source-data, schema, dependency or CI change.

Reuse `analytics.snapshot.connected` for role/schema/time/statement controls and
`graph.pilot_archive.recover` for descriptor-safe bounded bytes. The new reader
does not require a Diavgeia SQL projection. Recompute all admitted pages through
their supported installed adapter and compare record hashes, normalized forms,
indices, identifiers and quarantine reasons. Verify all selected pages, even when
there are no matches. Source tables never receive a repair or fallback fetch.
Runs with no pages retain partial-coverage disclosure; their bindings provide no
bytes and are not used for recovery. Complete-empty runs still need their empty page.

Keep counts/size preflights before materializing SQL JSON and cap canonical output
at 8 MiB. Only run/query lineage, identifiers, types/statuses/cancellation and
evidence locators enter the private artifact; omit names, amounts and subjects.
Four-positive real validation still needs the owner's actual private inputs;
no fresh source request is implied. Stop after the verified readout PR.

## GEMI AFM lookup: delivered (2026-11-25), kept for the decisions and the risks it answered

**Status:** L1 to L6 and the comparison (L5a to L5c-1) are merged; the record is in `tasks/todo.md` and
`docs/verification/gemi-afm-l6.md`, `gemi-afm-l5c.md`. Open: importing the L6 runs into the owner's database. The text
below is the plan as it stood before the work, not the current state.

[SPEC-gemi-afm-lookup.md](../docs/specs/SPEC-gemi-afm-lookup.md) (2026-11-20) proposes `GET /companies?afm=` so a KIMDIS
reported tax number can be looked up in GEMI without finding the registry number by hand. Evidence and candidates only: every
response archived before parsing, a fixed outcome vocabulary per AFM, no hit chosen for the investigator, no identity link.
Slices L1 spec, L2 pure parser, L3 collector, L4 archive verification, L5 import plus the comparison outcome
`queried_not_found_at_observation` (migration, owner approval first), L6 live pilot on the owner's machine with an
equivalence check against `GET /companies/{arGemi}` and a latency measurement. Nothing is implemented until the owner approves
the spec and decisions D1-D6. Main risks: a search hit not equal to a profile (checked in L6), profile latency of 30 s or more
against the 300 s run limit (measured, then amended in the spec), personal data of sole traders (private archives, redacted
publication). No dependency, CI or source-schedule change. Preserve all earlier tasks.

## Active V1-05 S2: time model, measured before it is written

Owner approved the [semantic model spec](../docs/specs/SPEC-semantic-model.md) on 2026-11-20 with decisions D1-D5 as
recommended. S2 defines how `source_submitted_at` and `source_updated_at` become a calendar period. Their
text format has never been measured on real data, so nothing is parsed from a guess. Two PRs, in order,
with an owner step between them.

**S2a, measurement (read-only, no behaviour change).** A new `scripts/semantic_census.py`, modelled on
`scripts/diavgeia_link_census.py`: read-only session, every query written out in full, fixed exit codes, output
of counts and shapes only. It reports, over `nima.record_versions` of KIMDIS records (distinct source IDs and
stored versions both counted): for each of the two date fields the number present, absent (key missing), null
and empty, and the top shapes with counts, where a shape is the text with each digit replaced by `9` and each
letter by `A` (this exposes separators, a `T`, a zone suffix such as `+99:99` or `Z`, and length, but never a
value); for supplier tax IDs the occurrence count and classes (nine ASCII digits, all zero, one repeated
non-zero digit, `123456789`, leading zero, other length as a length histogram, non-ASCII digits, null/empty) and
the supplier country-code counts. It prints no name, tax number, amount, date value or title. Tests on the
`pg_dsn` fixture with synthetic rows: each class and each shape bucket, the empty database, and an assertion
that no input value appears in the output; 100% line and branch; each query mutated once to see a test fail.
Owner step (replaced 2026-11-20): the pilot database is unreachable, so the census ran on a local database rebuilt from
one small bounded capture; see `docs/semantics/date-format-measurements.md`. A wider capture needs approval.

    NIMA_DATABASE_URL="<read-only>" uv run python -m scripts.semantic_census --top 20

**S2b, time model (after the owner's measurement).** `src/nima/semantics/timemodel.py`, pure, stdlib only. Measured on 203 real records (2026-11-20): the submission date is a zone-less ISO date-time with a
fraction of one to three digits (owner decision), the update date is date-only, and nothing carries a zone, so
there is no zone conversion and no time zone database.
One parser per *observed* shape and no fallback guessing. Outcomes `parsed`, `absent` and `unparseable`, with the
source text always retained; period is the calendar month in Europe/Athens (decision D2); a zone-less value is taken
as Athens civil time and says so in the result, and a value with a zone suffix or offset is unparseable until a
measured shape justifies a rule. Tests: one case per measured shape, month and year boundaries, leap day, malformed and
out-of-range text, and invariants (the same text always gives the same period). The measured shape table goes
into `docs/semantics/` as numbers only. D4 follow-up: the measured tax-ID class frequencies are recorded and any
further placeholder rule is proposed to the owner, not adopted.

Main risks: a format mix larger than expected (mitigation: each shape is explicit and the rest is
`unparseable`, counted, never dropped); a time-zone suffix or a date-only shape giving different months near
midnight (mitigation: explicit boundary tests); the census itself leaking a value (mitigation: shape-only output
and the no-value assertion). No migration, dependency, CI or source-request change. The D5 reference-sharing
measurement belongs to S6. Preserve all earlier tasks.

## Active V1-04: source boundaries for a second feed

Owner approved the [spec](../docs/specs/SPEC-source-boundaries.md) on 2026-11-19. S1-S4 are delivered (#154,
#155, #156, #157); N1 (#158) and N2 (#159) are delivered; S5 is gated on the owner naming a dataset. Dependency order, each a
separate review-ready PR with full gates and hosted exact-head jobs: S1 freeze the import graph
with a shrink-only baseline (no behavior change); S2 the neutral `SourceAdapter` protocol and a
`KimdisAdapter` wrapper; S3 move the page store, collector and replay onto the protocol with
KIMDIS as the default and a byte-for-byte regression; S4 two synthetic adapters of different
shape and one conformance suite for all three; S5 (gated, optional) a real small public dataset
only after the owner names it, its reuse terms are checked and a network host is allowed. Main
risks: touching the evidence path in S3 (mitigated by byte-for-byte equality and the unchanged
collector/projector access necessity tests) and the existing five-package import cycle, which is
recorded and not fixed here. No migration, dependency or CI change; no live source request.
Preserve all earlier tasks.

## Completed checkpoint C5: source acceptance and readiness

Owner merged #132 to main at `6fbddc9`, then #133 into its feature base at
`122e7e8`. Owner then merged #134 at `ad62fb3`; command reachability from main
is now verified, with all promotion checks passing. Preserve existing app/tests/CI.

C5a verifies branch reachability and opens the content-identical promotion. C5b
assesses delivered/live/prepared source capabilities and records a stable,
explicit analytics-core readiness rubric. C5c captures and inspects the official
AADE catalogue, mapping and terms; freeze the five-column/release/reuse acceptance
boundary before selecting a parser. C5d validates docs/links, runs required full
gates/audit and exact-head hosted CI, then stops at owner review. No new app
feature or source schedule is activated by a documentation checkpoint.

Observed: both PDFs captured/hash-verified; 430/617 pages, two sampled text pages
each, first correspondence table visually checked. Complete extraction is not
validated. Transitional identifiers and reuse restrictions block automatic
assumptions, not independent DataOps work. Runtime KAD adoption stays pending
its explicit acceptance gates. Health/freshness and failure logging are the next
independent implementation candidate while that source acceptance is resolved.

## Active checkpoint C4: reviewed deployment and CPV references

Owner merged #131 at `7bdf5da` following #130. Prior final code `ec6402e` passes all
three jobs in run 44290911542; C3's combined local gate is 2,213/93.05% with clean
audit. Continue the same taxonomy roadmap without discarding human/model work.

C4a performs private deployment of reviewed 0009 only: fresh native source backup,
verified owned restore/migration, then migration of the unchanged pilot, narrow
existing-role grants, selected prior metadata promotion, retry/refusal/readout
checks and owned cleanup. No new source capture or schedule activation.
C4b inspects official CPV data/reuse terms, freezes source/format/hash/language and
matching semantics, then implements an offline bounded parser with adversarial
and real-release checks. Source data stays outside Git. Empty download responses
are rejected, not used as dictionaries. C4c adds private publication/matching and
CLI as thin slices, with reported metadata unchanged. C4d runs meaningful mutation,
full local gates/audit, package checks and exact-head hosted jobs before owner
review. Actual dictionary scope is frozen after inspecting the source bytes.

Observed C4 scope: OP-TED SDK 1.15.1, CPV 2008, explicit ell/eng, base-code
membership only. Real-release completeness checks cover 9,454 entries in both
languages. The whole batch passes 2,285 tests/93.27% and a clean audit; meaningful
duplicate-code/version-guard mutations are rejected and restored. Packaged reference and SQL commands reproduce the retained bytes. Exact-head
hosted jobs remain the final handoff gate. No company-source
request, model or human-certification claim is added.


## CI correction for replay promotion

Owner reported PR #127 CI failure. Exact-head run 44163644708 passes quality and
source-worker egress but fails the Compose installed-module smoke check: it still
asserts seven migrations after 0008 was added. The application migration succeeds;
the hosted traceback points to that stale count. Continue the same authorized
promotion plan; do not alter the live pilot or any application/data contract.

Use the CI skill and reproduce the original embedded check in an owned disposable
Compose stack. Replace the version literal with public `validate_schema` on the
existing connection, checking current packaged history and checksums. Preserve the
three empty-ledger checks, UID, time zone, deployments, disabled schedules and all
quality/security gates. This strengthens the smoke contract and avoids another
hard-coded schema version. No permission, threshold, dependency or timeout change.

Files: `.github/workflows/ci.yml`, this plan, `tasks/todo.md` (three). Verify old
embedded check fails, corrected check passes on the same installed image, corrupt
history is rejected and only the owned Compose resources are removed. Run required
local checks/audit, push a fast-forward correction to the existing PR branch as
StamKavid, then inspect all three jobs at the new head. Hosted success is required
before reporting CI fixed; do not merge automatically.

Observed locally: the exact original embedded database block fails after applying
0008; the corrected block passes and rejects a deliberately wrong checksum at the
same migration row count. All empty-ledger assertions remain. The isolated image
build passed, but Compose startup hit the Docker daemon's disk limit while pulling
PostgreSQL. Only the owned stack/image were removed; the disposable native test
database was also removed. Do not call that a local Compose pass. Full local
quality/audit and the corrected exact-head hosted run are recorded with the PR.

## Current extension: explicit SQL replay promotion

Owner merged #126 at `ecb5a85`; all three exact-head jobs passed in run
44154596290. Continue the authorized SQL promotion follow-up under the
[source contract](../docs/specs/SPEC-source-ingestion.md#dataops-increment-explicit-sql-replay-promotion).
No source access/dependency/CI change. Keep human PV10, request/refresh version
policies and metadata/model work open. This is an extension of the same plan.

P1 records the contract/plan/tasks (three files). P2 adds migration 0008, its
registration and minimal latest-version regression expectations (five files,
including `tests/test_replay_promotion.py`). P3 exposes shared public preparation
and the existing run lease key, then implements bounded atomic SQL promotion
(replay, run storage, promotion module and its two test files; five files).
P4 adds the archive promote CLI and real CLI regressions (two files). P5 verifies a private migrated pilot clone, mutation/crash/concurrency,
full local gates and then delivery PR/hosted checks/owner review. Work sequentially.

Use `nima_processing` for immutable derived batches/results; retain the 26 existing
`nima` tables. The migration journal gains version 8; no original migration body
changes. Promotion uses the selected canonical hash, verified originals, a shared
source lease/recheck, and one explicitly READ COMMITTED write transaction. Only complete/quarantined captures;
explicit scope/hash/version, no implicit activation/freshness or default metric.
Processing and observation times remain separate. No source-table write grant is
needed by the promoter. New SQL ownership/grants are explicit operator concerns.

Verify migration upgrade, current NOLOGIN ownership, limited principal behaviour,
bulk insertion, retry/conflict, stale scope, quarantines/exact money, and real
process death at SQL commit boundaries. The private pilot proof runs in a clone;
keep the live pilot, original readout/evidence and all three HTTP guards unchanged.
The app has no database migration or source-fetch fallback during promotion.

Observed: 42 focused promotion cases pass, including upgrade/ownership, exact
money, immutable rows, limited roles, stale scope, conflict, concurrent retries
and actual SIGKILL before/after commit. Final review reproduced a repeatable-read
role-default failure; explicit READ COMMITTED fixes it and both default-isolation
cases pass. Removing the selected-hash guard fails its regression; it is restored.
The migrated private clone passes with unchanged source data/counters/readout,
explicit NOLOGIN ownership and limited promoter/reader controls. The original
pilot database, originals and HTTP guards remain unchanged. Native constraint
formatting was checked by the retained PostgreSQL reparse/boundary proof. No new
source requests. Final local `just check`: 2,093 cases/93.10%; `just audit`: clean.
The built wheel contains the final code/migration. Hosted checks and owner review
remain part of delivery; private proof stays outside Git.

After review, apply the pilot migration in a recorded maintenance step. Then
continue durable request/refresh version-policy handling, queryable buyer/CPV/KAD
metadata and isolated Greek model evaluation. SQL promotion does
not itself certify a metric, choose a new model or constitute human validation.

## Current extension: offline normalization replay

Owner merged #125 at `d98a971`; all three exact-head jobs passed in run
44146760312. Continue the approved replay/version work with the
[source-ingestion replay contract](../docs/specs/SPEC-source-ingestion.md#dataops-increment-offline-kimdis-normalization-replay).
Assume one local operator, PostgreSQL 17, existing private originals and no source
requests. Retain PV10 and all pending metadata/model/SQL-promotion work.

AR1 freezes the bounded replay contract (source spec and these task documents,
three files). AR2 implements the complete read-only SQL → verified originals →
explicit installed normalizer → private dataset path, plus CLI/tests (four files).
AR3 runs required gates, mutation and existing private pilot checks, then publishes
one reviewable PR. Execute sequentially; no delegation or new dependency/migration.
This is the same owner-authorized DataOps plan; continuation already authorizes
routine implementation within this scope.

Version boundary: source-run normalization identity is historical lineage, target
normalization is an explicit installed version. Do not compare historical identity
to current constants or pretend an unavailable normalizer exists. Replay creates
an independently versioned dataset with original observation times. It cannot
write evidence/projections or change metric results; SQL promotion and durable
request/refresh compatibility are later scoped work, not silently claimed fixed.

Use a closed read-only repeatable-read SQL snapshot, shared descriptor-safe blob
recovery and canonical private publication. Reject bad envelopes/metadata/bounds;
quarantine invalid records. Preserve prefix status, original source hash/pointer,
Greek text, Decimal money and duplicate occurrences. No pages is no dataset;
committed empty is a valid empty dataset. Test before implementation, then review
correctness, privacy, resource bounds and deterministic replay. Verify the private
pilot offline with unchanged data/originals/readout. No human task is fabricated.

Observed: 56 new replay cases plus 43 archive-verifier regressions pass, including
actual reader CLI execution, historical quarantine reprocessing, snapshot closure,
relocation and valid-JSON tamper rejection. Removing the shared raw hash guard
makes the tamper regression fail; the original guard is restored. The existing
private pilot replays identically to persisted normalized versions with unchanged
26-table contents/counters/schema, originals, source guards and reader report.
No source request was added. Full local `just check` passes 2,051 tests/93.06%;
`just audit` is clean. Hosted checks and owner review accompany the delivery PR;
local results do not establish either. Private evidence stays outside Git.

Next after review: SQL replay promotion/version-policy handling, then queryable
buyer/CPV/KAD metadata, followed by an isolated Greek model evaluation.

## Current extension: preserve PostgreSQL startup roles

The owner merged #124 at `cae6fe2` and requested continuation; all three exact-head
jobs passed in run 44127404558. Address its observed ownership defect before
archive replay and metadata projection. This is the same approved DataOps work;
retain earlier recovery evidence and pending human/model tasks below.

Contract: public `storage.connection.connect` must preserve libpq startup settings
from explicit DSNs, environment and service configuration, including an authorized
NOLOGIN role. Keyword overrides must not replace `options`. Authenticate using the
normal driver, then apply the fixed session statement/lock timeouts (30 s / 5 s)
in autocommit mode before returning the connection. Preserve the existing 5 s
connect timeout. Invalid/unauthorized startup roles fail; never fall back to the
login user. If timeout setup fails or is interrupted, close the actual connection
and propagate the original error. No new API argument or SQL migration is needed.

Sequence: reproduce wrong schema ownership with a real role-bound migration →
minimal connector fix → environment/service, limits, denied-role and cleanup
regressions → local gates/private pilot verification → PR/hosted checks/review.
Five files: connector, `tests/test_connection.py`, operator runbook, these two task
documents. Execute sequentially; no new source requests, dependency or CI changes.
The operator runbook records the living contract; the prior drill remains a
historical observation rather than being rewritten as though the bug never existed.

After synthetic real-PostgreSQL tests pass, repair only the private pilot's `nima`
schema and its project objects to the already-configured NOLOGIN owner. Require
the retained verified native backup, expected old owners, no running collection,
a migration advisory lock, one bounded DDL transaction and exact scoped identifiers.
Do not use cluster-wide REASSIGN OWNED. Record prior owners for rollback. Check all
26 table contents/counters and effective daily-role policies remain unchanged;
verify actual new owners, role-bound migration replay, archive integrity and
identical reader output. Never move original evidence or activate a source to
verify the repair. Existing deployments receive no automatic ownership rewrite.

Acceptance: real migration creates schema/relations/sequences/functions under the
requested role; native DSN/environment/service behavior and fixed timeout values
pass; invalid role and setup failure/interruption return no usable connection;
legacy no-option operations still pass. A mutation restoring the old options
keyword must fail the ownership regression. Run `just check`, `just audit`, then
all three exact-head hosted jobs. Private pilot data/proof stay outside Git.
Next: archive replay/version handling → structured metadata → Greek model evaluation.

Eleven new connection cases and five migration regressions now
pass; the old options override mutation is rejected. Full local gates pass
1,995 tests/93.04% with a clean advisory audit. The private pilot's explicit
ownership repair passes with unchanged 26-table data/counters, logical schema,
original files, daily capabilities and reader bytes. Local/hosted gates and owner
review accompany the increment; no source request or automatic reassignment of
other databases occurred.

## Current extension: isolated SQL-and-archive restore drill

The owner merged #123 at `3e35bc4`; all three exact-head jobs pass in run
44098176598, and the owner requested continuation. AV1–AV2 are reviewed. Continue
with the [operator restore contract](../docs/operations/backup-restore.md), using
native PostgreSQL 17 tooling and existing application checks rather than a new
backup framework. Keep unfinished PV10, replay and metadata work intact below.

Sequence: RD1 freeze the procedure and owned-resource bounds → RD2 perform the
private native dump/fresh-cluster restore, equivalence and negative checks → RD3
record redacted evidence and required local/hosted gates. At most five public
files: the operator runbook, `docs/verification/restore-drill.md`, these two task
documents and `CAPABILITIES.md`. No source records/hashes/counts, credentials or
private helper scripts enter Git. No application/dependency/migration/CI change.

Use a quiescent bounded pilot; export one read-only repeatable-read snapshot for
comparison and native dump. Pair it with original archives/request/readout and a
separately anchored manifest. Restore into a fresh owned cluster on a different
loopback port/data directory with SCRAM and recreated scoped roles. Compare all
application rows, sequences and schema definitions, validate migrations, run the
archive check and reproduce the report through relocated private bindings. Test
missing/corrupt destination evidence, dump failure and privileges without editing
the source. Stop only the owned destination and verify source health afterward.

Record exact versions and checks, including failures; no result is presumed. The
initial same-workspace checkpoint is not a native restore and does not substitute
for this drill. Fresh local cluster is not a new host, off-host retention or an
RPO/RTO measurement. Absolute-path workflow resume and external Prefect state are
outside scope. Actual production backup/role policy remains separate.

After RD review: refine archived normalizer replay/version handling, then the
structured metadata projection (buyer activity, CPV, reported KAD) before an
isolated Greek-data GLiNER extraction/classification evaluation. Model scores stay
separate from reported facts; no model is selected or installed by this drill.
The private metadata-enrichment proposal retains the owner's latest steering.

The native drill now passes on PostgreSQL 17.11: all 26
application tables/counters and schema checks agree, including a PostgreSQL CHECK
reparse proof, effective role policies and identical relocated readout bytes.
Actual missing/corrupt/incomplete-dump failures and owned cleanup pass. The source
remains unchanged. Source bootstrap ownership differs from its configured role;
record/refine that migration-role follow-up rather than assuming options took
effect. The [verification record](../docs/verification/restore-drill.md) distinguishes
this fresh local cluster from off-host or production recovery. Full local gates
pass 1,984 tests/93.03% and a clean advisory audit. Exact-head hosted checks and
owner review accompany the documentation PR.

## Current extension: DataOps archive integrity — owner-authorized

The owner merged #122 at `7cabec0`; its three exact-head jobs passed in run
44086900388. The owner then requested delegated validation, received a bounded
technical pass with commercial/user limits, and authorized the next batch on
2026-11-17. The private agent assessment does not count as human review; PV10 and
metric certification remain open. Continue the existing source-ingestion foundation
with the [committed-page verifier](../docs/specs/SPEC-source-ingestion.md#dataops-increment-committed-page-archive-verification).
This extends the same delivery plan without closing or replacing pending work.

Assumptions: one trusted operator, PostgreSQL 17, explicit existing local archives,
no additional source requests, and no inferred sector mapping. The source-contract
metadata supports distinguishing buyer function, CPV category and GEMI KAD activity;
a unified sector dimension is future scoped work.

Sequence: AV1 record contract/plan/tasks → AV2 implement and verify the complete
bounded command → owner review/merge. Execute sequentially, no delegation. AV1
changes the existing source spec and these two task documents (three files). AV2
adds `dataops/__init__.py`, `dataops/archive.py`, its tests and minimal root CLI
routing (four files). Each task stays below five files; the PR includes both tasks.
The owner's current instruction authorizes this bounded implementation; no new
approval is needed for routine implementation choices within it.

The command freezes a read-only SQL metadata snapshot, closes SQL, then reuses the
existing public bounded archive-recovery API. Tests must distinguish zero pages
from a committed empty page, partial collection from integrity success, and frozen
metadata from later commits. Reuse public database/schema/filesystem APIs; no
private cross-imports, generic framework or layer-cycle refactor.

Risks: unsafe/missing originals fail without repair; changed body length/hash
fails; a large run fails before reading any body; CLI errors hide private values;
a partial run never becomes full coverage. The operation checks committed pages
only, not unindexed attempts or every database object. Reader privilege auditing,
full restore/replay and source-currentness remain separate scopes.

Verification: failing focused tests before implementation; actual limited-role
SQL/private-file tests, count/hash checks, mutation rejection, `just check`,
`just audit`, then all three exact-head hosted jobs. Exercise the finished command
on the existing private pilot without fetching sources; publish no source-derived
counts, identifiers or evidence hashes in the public PR. No migrations/dependency/
CI changes. AV2 now passes 43 focused cases and full local gates (1,984 tests,
93.03% combined coverage, clean audit). The existing private pilot verifies at its
original and relocated locations, with all 26 tables/files unchanged and no source
requests. A same-length corrupt-body test rejects the removed-hash-check mutation;
the shared helper is restored unchanged. Exact-head hosted checks and owner review
remain PR gates. Future increments: verified SQL-plus-archive restore, then explicit
normalizer-version replay, each with its own refined contract and tests.

## Current: first readout and pipeline validation — approved implementation plan

The owner approved the capability map through #108 at `9ff2eff`, reviewed the
subsequent conceptual quality/deduplication architecture and requested continuation
on 2026-11-16. The [semantic provider](../docs/specs/SPEC-semantic-layer.md) and
[analytics consumer](../docs/specs/SPEC-market-analytics.md) scopes are approved through
owner-merged #109 at `70e06d6`; all three exact-head jobs on `eb34535` passed in
run 43838968903. The owner approved this plan and merged #110 at `c964f4f` on
2026-11-16; its exact-head CI passed in run 43857399789. The owner reviewed/merged
PV1–PV3 and requested continuation, completing checkpoint V-A. Their exact-head
runs 43860790888, 43864276361 and 43867499092 each passed all three jobs.
The stacked merges put PV1 on main (`98b73fc`), PV2 on its feature base (`f5887e8`)
and PV3 on the next feature base (`7438923`). Integration PR #114 promotes their
already-reviewed combined tree to main; no new implementation is hidden in it.
PV4–PV5 proceed from that combined state, and new PRs target main explicitly.
The owner merged #114/#115/#116 into main, ending at `7b6397e`, and requested
continuation on 2026-11-17. All three exact-head jobs passed for PV4 in run
43912312467 and PV5 in run 43922239422, completing checkpoint V-B. PV6–PV7 now
deliver the CLI and operational proof. The owner merged #117/#118 into main at
`3dca868` and requested continuation on 2026-11-17, completing V-C. All three
exact-head jobs passed in runs 44038279239 and 44040022546. PV8–PV9 execute the
isolated candidate and comparison. The owner merged #119/#120 at `3cd4f77` and
requested continuation on 2026-11-17; all three exact-head jobs for PV9 passed in
run 44053781048, completing V-D review. Retain packaged SQL and Prefect; dbt stays
isolated as recorded in the [report](../docs/history/experiments/pipeline-dbt.md).
The owner merged readiness #121 at `7c46d31` and explicitly requested configuration
and next steps; its three exact-head jobs passed in run 44081199621. Under that
authorization the bounded KIMDIS proposal was executed: private database/roles,
originals, request, nonempty readout, identical offline replay and automated
direct-source checks are complete. The attempt allowance is exhausted; no schedule
or paused egress work was activated. PV10's [record](../docs/verification/market-readout.md)
keeps source-derived results private and human review/task observation pending.
New PRs continue to target main explicitly.

Deliver one private evidence-linked supplier–buyer count, then compare the same
known-answer data through a bounded isolated dbt project. The accepted direction
and experiment contract are in [pipeline quality validation](../docs/pipeline-quality-validation.md).
The source stages, reported-only identity, revision/cancellation rules and resource
bounds remain those of the module scopes. Offline implementation/replay needs no
GEMI key or source request. The separately authorized real capture is recorded above.

### Boundaries and dependency order

```mermaid
flowchart TD
    PV1[PV1 shared definition and SQL oracle] --> PV2[PV2 read-only SQL snapshot]
    PV1 --> PV3[PV3 closed private request]
    PV2 --> A[Checkpoint V-A]
    PV3 --> A
    A --> PV4[PV4 original-evidence reconciliation]
    PV4 --> PV5[PV5 deterministic cited artifact]
    PV5 --> B[Checkpoint V-B]
    B --> PV6[PV6 CLI readout]
    PV6 --> PV7[PV7 failure/replay validation and runbook]
    PV7 --> C[Checkpoint V-C: offline result]
    C --> PV8[PV8 isolated dbt environment and models]
    PV8 --> PV9[PV9 comparison and adoption decision]
    PV9 --> D[Checkpoint V-D]
    C --> PV10[PV10 protected real-data and analyst pilot]
```

Execute sequentially without delegation. Review each checkpoint before the next
batch. Each task changes at most five files and includes red→green tests plus the
required `just check`/`just audit` gates. Preserve all current CI jobs and ≥90%
combined coverage. Readout delivery does not depend on adopting dbt; the isolated
comparison follows the verified reference. PV10 can proceed after V-C when inputs
exist; it must not wait on a tool-adoption decision.

### Component contracts

**Provider and reference SQL.** Keep frozen policy/definition types in
`nima.semantics`; no database, graph, Prefect or consumer imports. One versioned
SQL calculation selects revisions before supplier filtering, handles tied
versions explicitly and counts distinct source IDs. Its definition hash binds
the rules and calculation. Hand-labelled expected record sets and the pure
policy independently check SQL, not merely another execution of the same query.
Package the SQL with the wheel and test installed resource access.

**Read adapter.** Add a narrowly public connection/schema-validation interface,
retaining legacy `_connect` behavior for existing callers. Do not move every
storage module or alter migrations. The new adapter checks supported migration
history and SELECT-only role privileges inside one read-only repeatable-read UTC
transaction, including inherited/column write privileges and schema CREATE.
Reject owners/superusers. Preflight row and serialized-byte bounds, validate all
selected run pages/versions/receipts/facts/mentions, compute SQL results and freeze
the exact tuples. Close the connection before filesystem operations.

**Evidence and result.** Decode the closed ≤16 KiB request using existing private
file reads; explicit archive bindings authorize reads. Recover every selected
page, including empty pages, through public `graph.pilot_archive` interfaces.
Re-normalize originals and re-derive projections, comparing every record and
ordinal with the frozen SQL facts. Use public normalizer/projection APIs, not
private cross-imports. A fixed failure publishes no result. Reuse canonical
private no-clobber publication with the consumer's tighter 1 MiB limit. Sort
stable semantic inputs; omit local archive paths, driver context and wall time.

**Operational proof.** The artifact is the bounded input/check manifest; there
is no new durable release table. Quality results distinguish invalid evidence
from legitimate unknown values and all five consumer outcomes. Persisted
normalizer replay, blocked refresh recovery, historical correction sweeps,
backup/restore, broad roles and deployed monitoring remain separate work. Running
the current parser on originals proves reconciliation, not those capabilities.

### SQL/dbt experiment and release decision

Execution preserves five-file increments: PV8 prerequisites, PV9 core models, then
a separate five-file evidence/status record (this plan, tasks, capability map,
validation contract and experiment report). This records the already-required
comparison without expanding application scope or skipping V-D review.

PV8–PV9 use only synthetic inputs and a separately named disposable PostgreSQL 17
database. Candidate direct pins are `dbt-core==1.11.17` and
`dbt-postgres==1.11.0` (PyPI metadata/license declarations checked 2026-11-16).
Resolution, license/advisory review, local connection and the synthetic comparison
now pass for the isolated environment; the experiment report records their limits.
Use a separate lock/environment under `experiments/pipeline_dbt/`; no changes to
application dependencies, runtime images, CI, source schedules or real archives.
Disable optional telemetry and review external runtime behavior before execution.
Package downloads are setup; actual model tests use the local database only.

The minimal project has observations, selected revisions and counts with explicit
input selection. Declare identifier/source-key seed types as text to preserve
leading zeroes; uniqueness tests respect observation/version grains. Compare full
eligible-record/evidence sets, cancellation totals, diagnostics and introduced-defect
behavior with the hand-labelled/reference path.
dbt model lineage is supplementary; keep record-to-original attribution. Report
exact versions, resolved lock hash, SQL/artifact hashes, setup effort, build/query
times and observed diagnostic value. Do not treat tiny-fixture timings as scale
evidence. License/security/compatibility failure stops this candidate. Adopt only
after V-D review; production dependency changes need a separate reviewed change.

### Risks, verification and completion

| Risk | Mitigation / acceptance |
|---|---|
| Revisions counted after supplier filtering | Later-removal/tied-version tests and exact contributing-ID oracle |
| Receipt presence hides bad facts | Re-derive all facts/ordinals from verified originals |
| Live writes change a multi-step analysis | Freeze exact tuples in one transaction; experiment uses the same sealed export |
| Empty capture confused with absence | Five explicit consumer outcomes, including unresolved selection |
| New adapter repeats boundary problems | Public DB entry points; provider import-direction test; no generic rewrite |
| dbt becomes a prerequisite or leaks data | Deliver reference first; isolated synthetic DB/lock, private artifacts, no cloud account |
| Metadata licenses or compatibility mistaken for proof | Inspect resolved distributions, audit and exercise actual PostgreSQL 17 before comparison |
| Data/analyst unavailable | Keep PV10 visibly blocked; do not label synthetic results product validation |

Normal focused tests are specified per task. Full local gates are `just check`
and `just audit`, followed by all three exact-head hosted jobs. A local result is
not hosted CI evidence. No further live collection, merge, deployment or external
contact is implicit. Before shared/live operation, complete the separately scoped
reliability controls retained in the backlog.

Success at V-C is an installed read-only command producing the known answer with
all evidence/quality rules, replay and interruption checks. V-D records a measured
dbt decision, including an honest stop/no-adoption outcome. PV10 establishes
real-data/task evidence only when performed. No new completion percentage follows
from this plan.

New RP3–RP9 work remains paused; existing code, pins, tests and old PE2–PE3 work
stay intact below. #106/#107 completed offline R-A; no deployed egress is verified.

## Paused: accepted acquisition stack and remote egress implementation plan

The owner accepted [ADR-0004](../docs/decisions/0004-bounded-http-and-browser-acquisition.md)
and reported merging #104 on 2026-11-16. GitHub confirms scope merge `f894800`
and all three exact-head checks on `b29eefe` passed in run 43810311235. The
[remote scope](../docs/sources/remote-worker-egress-pilot.md) is approved. This
implementation plan was owner-approved in a later turn after #105 merged at
`0536808`. RP1–RP2 are authorized; later checkpoints remain. The first slice
implements offline configuration loading, not the proposed prepare/verify CLI.
RP1 is owner-merged in #106 at `2e189f3`, with 110 focused cases and passing local
gates (1,683 tests/92.62%) and all three hosted jobs passing. RP2 is also
owner-merged with all three hosted jobs passing; the later instruction pauses
new work after the completed offline R-A checkpoint. RP2 implements immutable private bundles through Python helpers, still
without prepare/verify commands or runtime execution. Bundle reads require the
manifest hash independently retained from preparation; consistent member/manifest
rewrites cannot silently acquire the original identity. RP2 has 38 new cases,
148 combined cases and passing local gates (1,721 tests/92.69%, clean audit).
The local and hosted gates plus owner merges complete offline R-A. Credential
references are metadata-checked regular single-link files of
1–16 KiB; their contents are never read by configuration loading. The [benchmark](../docs/research/acquisition-library-comparison.md)
selects HTTPX/Playwright with Prefect above bounded adapters; it proves no remote
or Publicity behavior. PostgreSQL/private originals remain the storage baseline.

### Deliverable and dependency order

Prepare a private configuration bundle without network access, then provide an
operator-run controlled-endpoint verifier on the declared remote host. Implement
small sequential PRs: RP1 configuration → RP2 bundle → checkpoint R-A → RP3
observer protocol → RP4 remote policy → checkpoint R-B → RP5 owned runtime → RP6
independent cleanup → checkpoint R-C → RP7 case/receipt reconciliation → RP8
commands/rehearsal → checkpoint R-D → RP9 actual remote experiment. Each checkpoint
requires human review before the next pair. Plan approval permits the listed
implementation work; purchasing/provisioning, source activation and CI/dependency
changes are not implicit. Keep already-authorized PE2–PE3 below available, without
deleting or marking them complete. Execute sequentially, without delegation.

### Closed configuration and artifact contracts

RP1 freezes exact nested fields/types and tests in `remote_config.py`, using a
closed `version=remote-worker-config-v1` JSON object with these required groups:

| Group | Required fields and validation |
|---|---|
| `host` | `label` (1–64 ASCII letters/digits/hyphens) and `expected_gateway_ipv4` (one public IPv4); declared context, never host attestation |
| `probes` | Exactly three unique `role`/`hostname` objects: `allowed`, `invalid_tls`, `denied`; canonical ASCII DNS hostnames, HTTPS port 443, no URL/path/credentials/IP literals/wildcards; explicit operator-controlled approval required |
| `observer` | `authority` (one separate controlled HTTPS authority on 443) and `credential_file` (owner-only absolute path); fixed nonce-bound read/control paths; unavailable to the worker |
| `paths` | Absolute private `state_dir`, `gateway_credentials_file` (bounded path strings); outside Git, no symlinks/unsafe ancestors; actual credentials never enter receipts or terminal output |
| `network` | `front_subnet`, `back_subnet` (nonoverlapping private IPv4 subnet strings); exact addresses/ownership validated against this host before mutation; overlap with existing routes/networks fails |
| `runtime` | `pins_sha256`, `gateway_image_id`, `helper_image_id`, `worker_image_id` (exact reviewed hashes); existing package/browser/seccomp pins retained; no mutable tag or implicit pull/build |
| `limits` | Exact integer fields `max_cases`, `run_seconds`, `cleanup_seconds`, `attempt_seconds`, `response_bytes`, `receipt_bytes`; positive bounded values, cleanup reserve at least 60 seconds, tighter values may fail but never weaken a required case set |

No optional arbitrary executable/argv, compose file, shell, proxy-rotation list,
source URL or source credential is accepted. Reject duplicate JSON keys at every
level, unknown/missing keys, booleans as integers, nonfinite numbers, oversized
strings and placeholders. Limit configuration to 16 KiB; path strings to 4,096 characters. Require cleanup reserve
less than run duration; configured limits never raise the scope ceilings. Probe addresses are
resolved only during verification, at most eight public IPv4 answers per host;
reject empty/mixed-private answers and pin the exact approved set for that run.
A changed set requires a new validated policy, never a wider allowlist. The
observer control authority is separate from the worker's probe destination set.
DNS validation cannot establish operator ownership; that remains a recorded
human prerequisite. Known GEMI/Publicity destinations cannot be substituted.

RP2 publishes a canonical `remote-worker-bundle-v1` manifest plus bounded reviewed
configuration/policy-template material, total at most 1 MiB, to 0700/0600 paths.
It contains references to private credential files, not credential bytes. Reuse
`evidence.artifacts` no-follow reads and canonical no-clobber publication; never
initialize company archives. Pin each object's bytes/hash and reject changed,
conflicting, extra or missing objects on read. An unchanged bundle can be reused;
a new observation requires a fresh run ID. A bundle carries no verified flag.

RP7 defines a separate `remote-worker-verification-v1` receipt with
`scope=controlled-remote-endpoints`. Required fields bind configuration/bundle,
policy, actual image IDs, host/namespace/process observations, fresh run nonce,
UTC times, all named case/control results and verified owned cleanup. Declared
and observed context remain separate. `boundary_verified` can be true only for
one complete actual controlled remote run. `publicity_egress_verified`,
`company_origin_verified` and `production_ready` are always false; no identity or
anonymity assertion exists. Local rehearsal uses a distinct test-only scope and
cannot decode as remote success. Missing evidence, zero/partial case sets,
interruption, exceeded bounds or incomplete cleanup cannot produce success.

### Reuse and isolation

Reuse private filesystem/canonical publication, bounded structured subprocess
capture, sandbox/process checks and existing packet/case concepts where their
contracts fit. Existing `FixturePolicy`, `FixtureStack`, fixture target/observer
formats and receipt decoders are intentionally fixture-only. Do not subclass them
into a live mode, change globals or relax `external_networks=False` to make a
remote profile pass. New modules own remote policy, lifecycle and receipts.
Any small shared primitive extraction must preserve all fixture behavior and
be reviewed explicitly rather than bundled into a large refactor.

The controller alone reads observer/gateway credentials and owns Docker control.
The worker receives neither observer access nor Docker/SQL/host namespace access.
Only the gateway has the permitted external path. Namespace setup helpers have
scoped temporary privilege; workload capabilities stay dropped, root read-only,
TLS normal, browser sandbox enabled and IPv6 observed disabled. No host-wide rule
flush, privileged workload, production network change or arbitrary metadata probe.
Use identified run-owned local canaries for host/metadata/packet negative tests.
Observer evidence is authenticated, bounded and nonce-bound; a timeout or client
send is never proof of zero delivery. Keep upstream environment proxy/CA policy.

RP4 must review runtime pins/remote asset differences before RP5 uses them. Existing
fixture pins are research inputs for controlled endpoints, not approval for
untrusted Publicity pages. No new scraping library, vector store or model is
needed. RP8 documents image acquisition as an explicit separate operator action;
`verify` never performs it. An unavailable host/image/control ends with a fixed
failure before browser/source work, not an alternative route.

### Case coverage, cleanup and verification

Maintain a closed named matrix derived from the scope, at most 30 cases, one
attempt each: allowed HTTP and browser HTML/script/image/XHR/fetch with observed
expected public IPv4/clean headers; direct IPv4, removed proxy, bypass, controlled
host/metadata/DNS/UDP/QUIC/STUN attempts; observed disabled IPv6; absent/invalid
proxy auth; actual gateway outage/restart; invalid TLS; redirects outside policy;
missing capability, deadline/interruption and supervisor cleanup. Every negative
case requires working independent positive controls, zero forbidden deliveries
and the appropriate packet/gateway evidence. Bind every observation to this run,
namespace, image set and policy. Never stitch observations across profiles.

Preserve the 600-second total ceiling, including at least 60 seconds reserved for
cleanup, 15-second attempt limit, 1 MiB response cap and 64 KiB receipt cap. RP6's
independent supervisor pins the controller/process identity and resource labels,
handles controller SIGKILL, cleans only exact run-owned objects and verifies
unrelated networks/data survive. Missing supervisor or unverified cleanup blocks
verification. Power loss/kernel compromise/malicious administrator remain outside
this guarantee; an interrupted receipt is never upgraded on retry.

RP1–RP2 use real private filesystem tests and forbidden-network/Docker sentinels;
RP3 tests authenticated nonce-bound responses, malformed/oversized/replayed bodies
and redaction; RP4 tests address/policy compilation and fixed destination bindings;
RP5–RP6 use controlled Docker/process cases with actual namespace ownership and
termination; RP7 requires independent expected cases, corruption/partial/fixture
receipt rejection; RP8 exercises the module CLI and full local rehearsal plus
one material policy-bypass mutation that fails before exact restoration.

Each slice runs its focused tests, `just check`, `just audit`, prose/link review,
and correctness/readability/architecture/security/performance review. Preserve
≥90% combined coverage and all existing tests. Every PR needs the three exact-head
hosted jobs; existing fixture success is only a regression check. Any new remote
integration invocation/CI privilege needs a separate explicit reviewed change;
local integration evidence must say whether it ran, rather than inheriting a
fixture job's result. No CI/constraint/dependency change is proposed here.

### Handoff and blocked inputs

RP8 implements only the scope's module-level `prepare`/`verify` commands, with
fixed redacted `remote_` failures and exits 0/1/2/130, no root CLI change or
schedule. Its runbook includes explicit prerequisites, the separate fixture versus
remote proof, privacy/secret handling, exact owned cleanup and a private
backup/restore check. The local kit can be reviewed without an actual host.

RP9 needs operator-owned host/access, stable public egress, approved independent
probe/observer endpoints and credentials, reviewed available images and backup
destination. These are missing. Actual remote acceptance stays blocked even when
the offline kit passes; the owner runs the prepared commands on that host.
Government-source traffic, billing/provisioning, company extraction/import and
production scheduling remain outside this plan. Publicity source-contract work
follows this boundary; API access is not needed for RP1–RP8 development.

## Preserved: evidence recovery and Publicity-first source priority

The owner approved [scope #98](../docs/graph/company-evidence-pilot.md) in a later
turn and merged it at `aef9f53`. The owner approved plan #99 and merged it at
`36bcb80`; PE1–PE3 are authorized. The latest instruction prioritizes Publicity
acquisition development, with the official API secondary while its key is pending.
METLEN remains the preferred candidate; exact entity identifiers, usable private
archives, selection window and accountable reviewer are not confirmed. Scope
approval supplies none of those inputs and authorizes no live acquisition.

### Owner steering: keep development independent of the API key

Use the [Publicity-first acquisition design](../docs/sources/gemi-publicity-fallback.md).
PE1 #103 is owner-merged at `b3ee7eb`, with all three exact-head hosted checks
passing. No remote worker/gateway exists yet. The owner merged the
[operator-run remote egress scope](../docs/sources/remote-worker-egress-pilot.md)
in #104; its approved implementation plan is above. Then develop the
protected Publicity capture/source contract, while the
remaining offline PE2–PE3 work remains available without API access. The owner also
requested self-hosted storage/retrieval research: PostgreSQL plus private original
files remains the baseline; pgvector/Qdrant/OpenSearch/Milvus/MongoDB are compared
in that design, with no new store adopted.

Manual intake and controlled browser fixtures are implemented; the live collector,
field extractor and channel-specific SQL/graph bridge are not. Current manual
captures do not replace complete API-profile imports in the approved graph reader.
Define that bridge separately rather than relabeling captures or weakening the
existing graph's evidence checks. Source-family cooldowns and fail-closed egress
remain; there is no automatic channel/IP switch after a block. Preserve existing
PE tasks and historical work. This owner-directed reprioritization splits PE1
from the earlier proposed combined PE1–PE3 batch; it does not claim checkpoint A.

### Outcome and dependency order

Build small internal offline helpers to recover referenced archive bytes and
reconcile them with one validated graph snapshot. Then run a private, nonempty
real-company audit with explicit human identity/context review. Mechanical checks
cannot declare a company identity verified or certify source truth.

PE1 bounded recovery → PE2 source reconciliation → PE3 integrated synthetic rehearsal
and operator recipe → checkpoint A (technical review) → PE4 real input gate →
checkpoint B (cohort ready) → PE5 real audit → PE6 measured handoff → checkpoint C.
PE1–PE3 can be built without a GEMI key or company data. PE4–PE6 remain input-gated.
Execute sequentially without delegation; preserve all earlier incomplete work.

PE1–PE3 target one focused implementation PR with five files in total: two internal
modules, their two test files and one runbook. Verify/commit each task separately,
then obtain checkpoint A review after the three tasks. Split an oversized candidate
into smaller reviewed PRs rather than expanding its scope or weakening checks.
PE4–PE5 generate private case files, not source-data commits. PE6 records only
reviewed non-sensitive measurements. No automatic merge or deployment.

### Architecture and trust boundaries

**Use the existing authoritative inputs.** Reuse strict comparison loading and
`graph.snapshot.read_snapshot` for a single read-only repeatable-read UTC snapshot.
Call `build_graph` once for the pinned graph and reuse the canonical encoder/private
publisher. Pin the comparison, embedded resolution and graph hashes from that same
read. Close SQL before archive recovery. A later review creates a separate artifact;
never compare a pinned audit with a subsequently changing review head. Do not add
SQL reads, imports, schema changes, migrations or shared normalization refactors.

**Recover only explicit references.** `src/nima/graph/pilot_archive.py` owns small
typed reference/result/limit definitions and bounded recovery. Operators supply an
explicit source/run/import-to-archive-root mapping; SQL paths and source strings
cannot select arbitrary files. Validate collector markers and digest-derived object
names. Reuse `nima.evidence.artifacts.directory`, `child_directory` and `read` with
creation disabled, private ownership/modes, descriptor-relative no-follow traversal,
regular-file checks and changed-file detection. Do not call the collector `Archive`
constructor: it initializes directories and changes permissions. Close descriptors
on every outcome. Hash-check actual bytes; missing/corrupt/unsafe evidence is a
recorded failure or fixed-code error, never a silent skip or automatic repair.
These primitives do not validate the separate Publicity manual-bundle format as a
GEMI profile; no capture-to-profile conversion is included.

**Reconcile with existing source semantics.** `src/nima/graph/pilot_checks.py` owns
evaluation-specific typed rows/results and reconciliation. It consumes a validated
typed snapshot, its deterministically rebuilt graph and recovered bytes; it does
not add a second general graph/report decoder. Enumerate every active `reviewed_as`
edge in the complete graph, including outside focus. Recover the procurement
occurrence, selected buyer context, accepted registry candidate and creating anchor
evidence; candidate and anchor may come from different imports. Bind exact subject,
contract-version, role/ordinal, event and current-revision keys. Recover candidate
references from the validated recorded-event provenance, including older imports.

Use `normalize_page`/`normalize_contract`, `normalize_profile` and `project_contract`
to check record hashes, existing record/field pointers and claimed values. Preserve
the normalizers' exact Decimal/text/null semantics; do not invent new identity or
date rules. Check contract source dates against raw bytes. Observation/review times
belong to pinned SQL/receipt context, not the response body; state that trust limit.
Do not claim whole-archive/issuer authentication or independent observation-time
corroboration from a body hash. Recovered profile values absent from stored selected
field context remain explicit human checks, not fabricated machine comparisons.

**Keep assessment separate from verification mechanics.** Helper output records
per-check recovered/missing/mismatch/unknown/not-applicable rows, exact keys/locators,
private expected/observed values and checked/required counts. It never emits
`verified_selected_cohort`. Human review records identity rationale, conflicts,
reviewer/self-review, required checks and the final scope-defined outcome in the
private assessment. Required identity/provenance checks cannot be waived as unknown;
source-consistent unknown money/dates remain unknown. Empty denominators cannot pass.
Retain graph assurance fields and `automatic_identity_links=0` unchanged.

Use existing Python 3.12/uv/just/PostgreSQL 17 dependencies. These are internal
evaluation helpers exercised by tests and a documented local Python recipe;
there is no new root CLI route, service endpoint or general evaluator API.
The scope's permission for small evaluation tooling is implemented only after this
plan is approved. New public interfaces need separate scope review.

### Finite evaluation bounds

Keep existing graph/report/SQL bounds unchanged. Add evaluation ceilings: 1–10
contract versions, 32 distinct raw object locations, 8 MiB per raw object, 64 MiB
cumulative raw bytes, 5,000 check rows and 32 MiB canonical output. Source codecs'
smaller limits still apply. Count each distinct root/digest read once; preserve all
reference aliases. Preflight reference counts and safe file sizes; enforce remaining
bytes during reads. Reject bool/negative/non-integer limits and overflow before
further work. No truncation or unbounded directory scans. Keep source bodies out of
results; discard cached bytes after reconciliation. Human notes retain the existing
4 KiB rationale ceiling. Any over-budget case fails closed and requires a smaller,
newly declared cohort, not silently dropped evidence.

Private case files use 0700 directories/0600 files outside Git. Reuse existing
canonical no-clobber publication for generated records; private local paths belong
only in the inventory, not reproducible assessment identity or terminal diagnostics.
No new manifest reader/wire format is needed: the runbook defines the private
selection/inventory/matrix records and shows their construction with existing
helpers. All original records, Greek text, conflicts and unknowns are preserved.

### Verification and checkpoints

PE1 tests unsafe paths/modes, symlinks, non-regular/changed files, hash mismatch,
missing objects and exact byte/count limits. PE2 tests independently expected keys,
wrong pointers/identity/role/version, exact money/dates, unknowns, repeated observations,
joint suppliers, older candidate/anchor imports, revoked links and outside-focus
active links. Tests distinguish mechanical source agreement from human adjudication.

PE3 uses real disposable PostgreSQL plus clearly synthetic collector-layout files.
Prove no HTTP/key lookup, SQL closure before file reads, unchanged all 26 relations,
unchanged archive bytes/modes/mtimes, graph-hash equality with existing graph behavior
and reproducible no-clobber assessment publication. Missing/tampered evidence and
zero active links must block success. A material hash-check/active-link mutation
must fail its regression before exact restoration. Run focused tests, `just check`,
`just audit` and all three exact-head hosted jobs; retain ≥90% combined coverage.
Record local prerequisites honestly; hosted worker fixtures do not prove live IP
protection. Documentation-only work gets link/prose checks, not mirrored new tests.

Checkpoint A requires technical review/merge and all required checks. Checkpoint B
requires confirmed entity/archives/reviewer, the frozen selection and nonempty target
participation/buyer context. Existing explicit import/review preparation, if needed,
finishes before the audit baseline; never manufacture acceptance to meet a target.
The audit itself is read-only. Checkpoint C requires reviewed findings/outcome and
safe handoff; a blocked/failed audit remains incomplete against real-pilot success.

### Risks and unresolved inputs

| Risk | Mitigation / stop condition |
|---|---|
| Key or real archives unavailable | Build/rehearse PE1–PE3; mark PE4 blocked, with no fixture-based real-company claim |
| METLEN brand spans multiple legal entities | Require one officially supported exact identity and record exclusions before selection |
| Hashes/SQL consistency mistaken for identity truth | Human adjudication and contradictions remain mandatory; scope-limited outcome |
| Older acceptance and anchor differ | Recover both exact imports and all complete active-edge references |
| Mutable files or later review contaminate the audit | Stable descriptor reads and one hash-pinned snapshot; new assessment for later revisions |
| Output leaks other selected parties or review notes | Focus retains full selection; keep all evidence/matrix private and review any redacted summary |
| Evaluation grows into a second product interface | Two bounded internal modules; reuse codecs/storage, scope new APIs separately |

The outstanding inputs are the exact legal entity/GEMI/AFM identifiers, private
archive/database/comparison locations, selection window and accountable reviewer.
The GEMI key, if received, stays in environment settings; acquisition/egress needs
its own authorization. Formal investigator usability/timing, UI, graph stores,
broader sources, analytics/ML and cited AI follow separate gates. Progress stays
approximately 33%: a plan, rehearsal or documentation adds no capability credit.


The completed delivery sections below preserve their historical status wording;
the active scope and approval status are recorded above.

## Ordered increments

1. Install the complete skill snapshot and record provenance.
2. Establish locked Python tooling and behavioral tests for snapshot integrity.
3. Add CI, security checks, review conventions, and architectural context.
4. Rename first-party package metadata to `nima-ai` and import namespace to `nima`.
5. Implement one contract-normalization slice with exact money, unknown-value
   preservation, source references, and evidence pointers. Use standard-library
   JSON/Decimal; introduce no model dependency into the collection path.
6. Document graph ontology, model candidates, detector coverage prerequisites,
   and the investigation workflow, with acceptance gates for each stage.
7. Verify private GitHub visibility, connect the remote, push the existing
   bootstrap main and the feature branch, then open a draft PR. Run hosted CI
   and verify available branch controls. Never merge the PR without authorization.

The task state is in `tasks/todo.md`. Remote controls and hosted CI cannot be
marked complete from local evidence alone.

## Risks

| Risk | Handling |
|---|---|
| GitHub credential fails | Continue local work; use the authorized GitHub integration once connected |
| A skill update changes operating rules | Pin the source revision, preserve full references, and review updates separately |
| Bootstrap checks look like product validation | State exactly which behavior is tested; ingestion has its own acceptance criteria |
| Private repository plan lacks branch rules | Verify support and report limitations; never claim protection from configuration alone |

## Source-normalization acceptance

- Decode source decimals without a binary-float intermediate; reject duplicate
  keys, non-finite amounts, malformed shapes, and out-of-range record indexes.
- Preserve missing bidders/suppliers, leading-zero identifiers, multiple supplier
  participation, cancellation state, and raw source timestamps.
- Attach the original response hash and record JSON pointer. Preserve the meaning
  of source reference fields; do not infer ownership, transfers, or bid collusion.

Verify with focused behavioral tests followed by `make check` and `make audit`.
The raw collector, archive, database, checkpointing, and crash-recovery guarantees
remain open work; this increment does not satisfy the full ingestion spec.

## Next slices

KIMDIS HTTP collection and bounded pagination → raw archive → PostgreSQL
observations/versions/outbox → restart/reconciliation tests → document evidence →
Diavgeia linking → GEMI enrichment. See `docs/architecture.md` for the later graph,
model, and insights roadmap. Stage completion requires its acceptance tests.

## Release planning checkpoint: v1.0 and agent handoff

The owner requested a complete versioned release plan on 2026-11-18 while the
separate contract-evolution PR #139 is being verified. The proposed
[release contract](../docs/specs/SPEC-release-v1.0.md),
[version roadmap](../docs/roadmap/v1.0.md) and
[agent backlog/handbook](../docs/maintainers-handbook.md#4-how-change-is-delivered) define acceptance and
dependencies through analytics-ready data, shared semantics, insights, serving
and a measured release. No package version, source activation or release changes.

Keep detailed slice specs and all pending tasks. Verify #139 main reachability
before using its historical gate. Next implementation candidate is V1-01's
bounded durable validation history; first freeze its exact result/attempt and
SQL/file recovery contract. The broader roadmap is proposed scope, not an
instruction to implement every card, deploy or publish. Main delivery/progress
and actual evidence, not roadmap checkboxes, establish what exists.

Citation consumer R1/R2 and R3 local proof are complete: 4,598 tests / 95.12%,
135 focused cases at 100% new-module line/branch, 22 rejected mutations, audit
and native isolated-wheel proof. Post-push exact-head hosted checks remain the
merge gate and are recorded on the implementation PR. No second feature begins
until this delivery is reviewable.

U1-A/B/C and the delivery candidate are implemented in the candidate: 276 focused cases,
100% U1/shared-file/CLI line and branch coverage, 22 rejected/restored mutations,
and early lint/type/security clean. Full local/audit/package and all exact-head
hosted results are recorded on the PR before review readiness. Main delivery,
real-source reconciliation and the wider V1-08 remain separate checks.
