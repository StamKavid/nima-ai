# Local buyer dossier browser view

## First user task

Open the buyer dossier, find a reported supplier, and download the original
page for one of its selected publications. The loopback server prepares one
operator-selected cohort or a pair of saved cohorts before startup. The browser consumes its versioned
JSON response and digest-scoped downloads. Configuration stays with the
operator.

## Interface and boundaries

The same `serve-buyer-dossier` command serves the page at `/`. It shows the
report's captured and resolved counts, coverage cutoff, source freshness,
data fitness and insight status. When two dossiers are configured, a selector
changes the cohort and clears the previous evidence and supplier filter.
Search filters supplier IDs within the
snapshot. Selecting a supplier uses the readout's source IDs and selected
witnesses to show publication evidence, including any tied observations.
Evidence shows the observation date, JSON pointer and the exact original
download. The browser renders source strings as text and performs no metric
calculations. Loading, empty cohort and request failure have explicit states.

Serve the page and its assets from the loopback origin with a private
noncacheable response and a same-origin content security policy. Use the
existing JSON contract and keep the exported HTML available to offline users.
Shared hosting, authentication and cross-cohort browsing are separate work.

Since 2026-12-26 the default is a participant view without original downloads or unconfirmed
supplier numbers. The task above needs `--show-private-data`
([ADR-0013](../decisions/0013-source-route-and-participant-view.md)).

## Acceptance

Use a restricted-reader fixture and Chromium to verify that supplier
selection reaches an expected publication and that the downloaded bytes match
the API digest. Check filtering, empty and failed responses, hostile source
text, keyboard control and mobile layout. Use loopback only and make zero
KIMDIS requests.
