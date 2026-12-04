# Company-first product roadmap

Nima helps people understand Greek companies and markets through traceable
public records. The first commercial pilot targets the **person responsible for
public bids at a Greek SME that already sells to public bodies**. The first
customer is their company. The person using Nima is the bids or commercial lead.

## First decision

Help the lead decide **whether one public buyer is worth pursuing for a defined
procurement category**. Start from the buyer or one CPV, show the suppliers
reported on relevant captured publications, and let the lead check which
relationships repeat and what the original award records say when available.

This is the best initial return-on-investment hypothesis. The decision repeats,
consumes team time and can affect bid preparation effort. Public procurement
evidence directly describes the buyer and incumbent suppliers. The broader
company-first profile and disambiguation journey still applies when a user
opens a supplier result. The [company profile field contract](company-profile-data.md)
defines the identity and evidence checkpoint.

Independent researchers and journalists remain secondary users of the same
source records, profiles and relationship evidence. A separate investigative
workspace follows observed demand and reliable evidence coverage.

## First pilot and return on investment

Recruit three independent Greek supplier teams that already work in the same
procurement category. Select one CPV they encounter regularly and one retained
cohort with enough comparable buyer and supplier records to run the task.
Municipal lighting is an example of a category to screen. The first category
depends on participant access and capture fitness.

- Ask each team to assess one buyer using their normal workflow, then repeat
  a matched task in Nima. Use the same evidence scope and record elapsed time,
  mistakes, evidence links and what the lead would do next.
- Show distinct captured publications, repeat suppliers, date coverage and
  the buyer's stated award reason where available. Keep company activity
  (KAD), purchased category (CPV) and unknown award reasons explicit.
- Treat the pilot as promising if at least two of three users complete the
  task unaided with correct evidence and choose to use Nima again for a real
  decision. Check whether at least one company accepts a paid pilot before
  claiming commercial demand. Measure research time saved using the observed
  baseline. Report revenue or bid-win effects only when separately measured.
- Compare on the same task against the tools the lead already uses, including
  [contracts.gr](https://www.contracts.gr/features/market-intelligence-tools),
  [Promitheies.gr](https://www.promitheies.gr/analisi-agoras) or
  [Diavgis](https://diavgis.gr/en/methodology) where relevant. These products
  already cover procurement research and parts of this workflow. The advantage
  to test is finding and verifying a useful change or relationship with less
  rework. Retained history and reliable reviewed links can strengthen that
  advantage over time.

The [data-first roadmap](../roadmap/v1.0.md) schedules this product test after
the source pipelines and certified analytics are ready.

## User journeys

| Journey | Path | Successful outcome |
|---|---|---|
| Find a company | Search by Greek or English name, recorded alias or ΑΦΜ. Choose from source-labelled results. | The user can distinguish similar names by their reported ID and source. An empty result explains the searched scope and keeps the query editable. |
| Understand its activity | Open Overview for reported company details and registered activities. Open Activity for captured public records. | The user can distinguish a registered activity from what a public body purchased and open evidence for either. |
| Reveal relationships | Open Connections. Read the relationship list or switch to its map. Expand from one publication. | The user can follow company → publication → buyer and optionally see other suppliers reported on the same publication. |
| Verify evidence | Select a relationship, view its source details and open the original. Return to the same selection. | The user locates the supporting record, identifies the edge meaning and can distinguish a reported identifier grouping from a reviewed company identity. |

## Keep, extend and pause

| Existing work | Role in the company experience |
|---|---|
| PostgreSQL evidence, ingestion, versioning, replay, DataOps and Prefect | Keep. They provide source records, durable history, coverage diagnostics and bounded refresh. The prototype uses a selected snapshot. |
| Source normalization, reported identifiers and review machinery | Keep. Read available names as source assertions. Add a scoped company lookup over eligible reported keys and dated name occurrences. Human-reviewed identities retain their stronger meaning. |
| Shared metrics, verified originals and buyer dossier | Keep. Reuse scoped reporting and original downloads. A buyer reached from a company can use the existing dossier where an eligible saved snapshot exists. Add a company read model for the reverse navigation. |
| Bounded graph export and exact cross-source citations | Keep as relationship and provenance references. Add a query for the company neighbourhood. Render a list and a map from the same returned relationships. |
| GEMI registry and Publicity fallback, egress fixture harness | Keep their documented roles. Start the pilot with captured procurement names and IDs. Registry enrichment and a deployed Publicity worker depend on coverage and access needs. |
| Local file exports, CLI, SSH rehearsal and operating scripts | Keep as supported verification and operator entry points during the pilot. Review a replacement only after its consumers and parity are known. |

This pass identifies reusable capabilities and deferred work. It does not
constitute a repository-wide unreachability audit. No service removal is needed
for the company pilot. PostgreSQL and Prefect stay in place. The egress fixture
stack is separate from the pilot serving path under the
[existing decision](../decisions/0005-market-intelligence-foundation.md).
A dedicated graph database, vector store, model and new orchestration service
can wait for measured needs.

## Delivery sequence

1. **v0.5 · Find.** Freeze one retained cohort and record expected results
   for accented and unaccented Greek, Latin names supplied by a source, exact
   ΑΦΜ, a duplicate name with different IDs and a no-result case. Use ranked,
   bounded, read-only PostgreSQL lookup. Preserve original spelling and source
   identity in the result. Ship when an analyst can find the intended party
   unaided and name the evidence used to distinguish matches.
2. **v0.5 · Understand.** Inventory the company profile fields first. Ship
   Overview with sourced registry details and reported KAD when available.
   Independently hand-check source pointers and unknown/conflict states before
   expanding the procurement Activity list, relationship view or analytics.
3. **Pilot · Reveal and verify.** Serve one company → contract publication →
   buyer path and allow a bounded co-participation expansion. Show the
   relationship list and map with identical, typed evidence. Measure fan-out
   and latency on representative data. If PostgreSQL misses a documented
   requirement, benchmark the same workload on the candidates in the
   [database review](../history/graph/database-candidates.md).
4. **v0.9–v1.0 · Validate and release.** Repeat the company task with analysts
   and manual baselines. Continue the existing certification, observed daily
   operation, off-host restore and clean-host release requirements. The company
   pilot does not alter the [release gates](../specs/SPEC-release-v1.0.md).
5. **v1.1+ · Extend.** Add broader registry relationships and corporate changes
   when justified by evidence coverage. Evaluate deeper graph traversals and
   cited AI on observed user questions.

## Design direction

Use Geologica and the Threaded Bracket. Put search at the front of the
experience, use Overview, Activity and Connections for orientation and reveal
record details in context. Keep the same evidence when changing presentation.
The approved design scope is a fictional prototype and one company pilot.

- [Apple Human Interface Guidelines on search](https://developer.apple.com/design/human-interface-guidelines/search-fields)
  informed findability and query refinement.
- [Apple Human Interface Guidelines on disclosure](https://developer.apple.com/design/human-interface-guidelines/disclosure-controls)
  informed the decision to keep the overview brief and reveal provenance on demand.
- [21st.dev Command Palette](https://dev.21st.dev/%40emiralbayrak038/components/command-palette)
  informed compact search results with a primary label and identifying detail.
- [Niccolò Miranda's Paper Portfolio on Awwwards](https://www.awwwards.com/sites/miranda-paper-portfolio)
  informed the use of distinct typographic scale and paper-like editorial spacing.
