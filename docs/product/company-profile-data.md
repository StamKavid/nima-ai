# Company profile data foundation

**Status** · Proposed. Feature implementation is paused for owner review.

The first company experience is a search result followed by a sourced profile.
Use the [Nima glossary](../../GLOSSARY.md) for identity and activity terms.
Use the [company-first journeys](company-first-roadmap.md) and this field
contract for the first retained-cohort implementation. Choose one cohort before
building a chart, graph service or classification model.

## What appears in Overview

| Section | Display | Evidence available today |
|---|---|---|
| Company name and identifiers | Reported Greek name, available English names or trade names, ΑΦΜ and ΓΕΜΗ number | [GEMI normalizer](../../src/nima/sources/gemi.py) preserves names, aliases and identifiers. [KIMDIS](../../src/nima/sources/kimdis.py) provides names and VAT identifiers reported on contract publications. Preserve the supplying source per field. |
| Registry details | Legal form, registry status as published, incorporation date, last reported status change, and branch flag when known | [GEMI contract](../sources/gemi.md) covers these fields with provenance. The status label does not establish a general active flag or current status. |
| Registered business activities | Exact reported KAD code and label, source-reported taxonomy version, activity type, and supplied effective interval | [Reported market metadata](../semantics/market-metadata.md) already represents these assertions. Promote an activity to primary only when its source type can be interpreted under the reviewed source contract. Otherwise show the reported activity list. |
| Company sector | A broader label only when an applicable, accepted reference mapping exists | [AADE KAD reference](../sources/kad-reference.md) records catalogue and crosswalk inspection. A runtime crosswalk and approved reuse scope for that reference remain open. Keep the reported KAD alongside any future annotation. |
| Procurement activity | Buyers and captured publications. CPV labels describe what was purchased; keep them on the record or in a procurement view. | [CPV reference](../semantics/cpv-reference.md), existing buyer readouts and exact archived originals. Buyer functions describe the buyer and have their own fields. |
| Address, ownership and officers | Omit from the first display until a reviewed field or relationship contract supplies them | Some inputs appear in a GEMI original, outside the normalized profile. Shared names and percentages alone cannot support person or ownership edges. |

The initial profile should work in these reviewable states:

- **Reported supplier only.** Show procurement names and reported identifiers
  with their sources. State **Registry profile unavailable in this snapshot**
  for registry and sector fields. Keep related public records accessible.
- **Registry evidence available.** Display supported fields, observation time,
  and originals after the source identity comparison passes the intended-use
  policy. Preserve the source comparison and review level.
- **Conflicting records or candidates.** Show source assertions side by side
  and retain distinct search candidates. A match on normalized name is useful
  for retrieval and carries no automatic identity decision.
- **Activity unavailable or ambiguous.** Keep missing, explicitly empty,
  historical and conflicting assertions distinguishable in the data. Use
  **Sector unavailable for this snapshot** when no supported grouping exists.

Keep the UI short. Show name, identity context and registry details first,
followed by registered activities. Give each section a source and observation
time with an evidence link. Preserve field-level digest and JSON pointer, the
reported value, taxonomy version if present, validity dates when supplied, and
any review or conflict state in the response. A procurement capture window
does not establish the validity period of a registry activity.

## First offline inventory

The [retained KIMDIS buyer/day capture](../verification/metlen-buyer-day-capture.md)
was re-normalized after verifying the archived page's SHA-256. All 24 eligible
supplier occurrences in 16 publications have a reported name. All 16 distinct
reported keys have a name, and six keys have more than one literal name
string. Keep those strings available to lookup while preserving the original
occurrences. This sample establishes name availability in one capture.
Registry linkage remains unmeasured for it, and no new source request was made.

The [bounded GEMI trial](../verification/gemi-afm-l6.md) found multiple registry
records per ΑΦΜ where branches repeated the head-office identifier. Preserve
each ΓΕΜΗ number and the branch flag when presenting registry candidates.

## Delivery gate

1. **Inventory a retained cohort.** Select 5–10 eligible companies or reported
   supplier groups. Count availability per priority field, capture dates,
   unresolved names/IDs and any GEMI profile matches. Include at least one
   missing or conflicting case if the retained data support it. Record source
   coverage privately and carry empty or unavailable fields explicitly.
2. **Implement one profile read model and name lookup.** Reuse the KIMDIS and
   GEMI normalized records, identifier policy, metadata contracts and evidence
   recovery. Keep official name, trade names and English variants as separate
   source values. Normalize Greek/Latin queries for lookup while preserving the
   original display. Run one bounded read on PostgreSQL for the selected cohort.
3. **Verify field-to-original parity.** Trace representative name, ΑΦΜ,
   status and KAD fields, if present, to an original. Check compound identifiers,
   unknown sector, older KAD versions, and conflicting names. Record where a
   field could not be verified and test the resulting fallback.
4. **Review one company task.** Ask a user to find the intended company, state
   its reported activity or explain why it is unavailable, and open the
   original. Start the activity, graph and analytics expansion after this
   checkpoint yields trustworthy inputs.

## Acceptance scenarios

Verify these through the company search and profile entry points when they
exist. Run over a saved snapshot and compare displayed values with the
originals. The same stored fixture should also exercise the browser journey.

| Scenario | Expected result |
|---|---|
| A reported supplier has accented and unaccented names | Lookup finds the eligible grouping and displays the actual reported spellings with their sources. |
| Two candidates have the same normalized name | Both remain selectable and retain their distinct identifiers and original evidence. |
| A head office and branch share an ΑΦΜ | The search can show separate ΓΕΜΗ profiles and the supplied branch flags. |
| The search finds only a procurement supplier | The profile shows procurement evidence and says registry and sector information is unavailable for the snapshot. |
| A registry activity has an older or unknown KAD version | The reported code, label and version state survive. A sector grouping appears only if a reviewed mapping applies. |
| An original is missing, altered or conflicts with another source | The readout shows the relevant evidence or conflict state and preserves the captured assertions. |

## Graph and analytics placement

The existing graph export and exact procurement citation paths provide
reference relationships. Start a bounded graph from reported supplier →
contract publication → buyer using the same profile identifiers and evidence
links. Authoritative evidence stays in PostgreSQL and the archive. Add
registry edges only when the sources and review policy can support their
meaning. Co-reported suppliers share evidence of a publication.

The existing readouts cover reported participation, CPV activity, buyer
concentration and observed change. Keep an evidence-linked Activity list for
the first profile. Choose the first analytics display after users demonstrate
a repeat question and the cohort supports its denominator and time basis.
Metric certification and release acceptance remain governed by the
[existing release contract](../specs/SPEC-release-v1.0.md).

Sources include [GEMI Open Data Swagger](https://opendata-api.businessportal.gr/opendata/docs/),
[AADE KAD transition](https://aade.gr/allagi-antistoihisi-kad-me-toys-ishyontes-apo-132026),
and [European Commission CPV](https://single-market-economy.ec.europa.eu/single-market/public-procurement/digital-procurement/common-procurement-vocabulary_en).
