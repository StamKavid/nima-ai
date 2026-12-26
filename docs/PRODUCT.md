# Product principles

Status: **draft for owner confirmation**, updated 2026-12-26. This page collects decisions
already recorded elsewhere so people and agents make the same choices. The linked
documents hold the detail. Unsettled points are listed at the end.

## Who it is for and what it does

The first user is the person responsible for public bids at a Greek SME that already
sells to public bodies. Nima helps them decide **whether one public buyer is worth
pursuing in one purchasing category**, using captured public records they can open.
See the [company-first roadmap](product/company-first-roadmap.md).

Researchers and journalists use the same records. They do not get a separate pipeline.

## What exists today

| Part of the job | State on 2026-12-26 |
|---|---|
| Collect and keep originals | Works for bounded KIMDIS, Diavgeia and GEMI requests. The seven-day KIMDIS run has not been done |
| See who supplies one buyer | Works in a local, read-only dossier over saved captures. Suppliers appear by reported tax number, without names |
| Open the record behind a count | Works for the operator. A participant gets the public KIMDIS reference instead, because originals can hold personal data |
| Narrow to one purchasing category | A separate report counts records by CPV code and month. The dossier cannot filter by it |
| Draft a bid | A first command finds open tenders and drafts a file from one declaration, with quotations and visible blanks. Its accuracy is not independently measured and no bidder has used it |
| Find a company by name, or see its profile | Designed, not built |
| Trust the number | Not yet. One of four metric definitions is provisionally reviewed and none is certified, so the insight withholds its answer |

No [release gate](roadmap/release-scorecard.md) has passed and no bids lead has used it. Live work
is in the [delivery plan](../tasks/plan.md).

## Principles

1. **Every claim opens its original.** A number without a path to the archived source
   record does not ship. Where the original holds personal data, a participant gets the public
   reference instead.
2. **Say what is unknown.** Missing, conflicting and unreviewed data are visible
   answers. They are never shown as zero, and never hidden to make a screen look full.
3. **Describe, do not accuse.** Repetition, concentration and shared participation are
   observations. Nima never states or implies fraud, collusion or ownership from them.
4. **Reported is not verified.** Keep a reported identifier, a reviewed identity and an
   analytical hypothesis visibly different.
5. **Count records, not money**, until an amount definition is reviewed. Never give the
   full value of a joint award to each supplier.
6. **Answer the buyer question before widening.** New sources, graphs and AI have to
   improve a real user's decision. A larger dataset is not progress by itself.
7. **Human proof beats software proof.** Passing tests show that the code does what we
   wrote. Only a hand reconciliation certifies a metric, and only an observed user
   shows that the product helps.

## How to word a claim

| Say | Not | Because |
|---|---|---|
| "Reported on 4 of 16 captured publications" | "Has 25% of the market" | We count captured records, not a market |
| "Reported supplier" | "Company", unless the identity is reviewed | A tax number in a record is an assertion |
| "Observed on 6 November" | "Current" or "real time" | We know when we looked, not what changed since |
| "Not in the later capture" | "Deleted" or "withdrawn" | Absence from a capture is not an event |
| "Reviewed definition" | "Certified" | Certification needs a recorded hand check |

## When principles pull against each other

- Correct and incomplete beats complete and uncertain.
- A smaller scope finished with a real user beats another capability finished in code.
- Reuse the existing metric and evidence path before adding a second one.

## How we will know it helps

- **First check.** One bids lead works on one buyer and one CPV, and we compare the result
  with their usual method. We record time, mistakes and what they would do next.
- **Pilot.** Three supplier teams try it. It is promising if at least two finish unaided with
  correct evidence and choose to use Nima again for a real decision.
- **Demand.** At least one company accepts a paid pilot before we claim there is a market.

Record a failed session as plainly as a good one. Do not claim time saved without a measured
baseline, or bids won unless that was measured separately.

## Not doing before v1.0

National coverage, wrongdoing scores, legal identity claims, spend estimates,
multi-user tenancy, a graph database, a vector store or an AI chat interface. The
[release contract](specs/SPEC-release-v1.0.md) is the authority on release scope.

## Owner answers · 2026-12-25

- **First user.** The bids lead at a Greek SME. This settles the difference between the
  company-first roadmap and the release contract.
- **GEMI.** Registry data waits until the first metric certification is recorded.
- **Sole traders.** Their tax numbers are masked before anyone else sees real data. Since
  2026-12-26 the dossier hides every number not confirmed as a company's.

## Still open for the owner

- How to tell a sole trader from a company.
- Which purchasing category the first session uses.
- Whether the interface is in Greek or English for that session.
