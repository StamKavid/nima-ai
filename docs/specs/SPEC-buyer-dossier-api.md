# Local buyer dossier API

## Goal

Give the first MVP frontend one read-only route from a saved KIMDIS buyer
cohort to supplier participation, its evidence coverage and the original pages.
This is the first V1-10 serving slice. One operator chooses a private buyer
evidence-view configuration with one or two entries.

## Contract

- `GET /v1/buyer-dossier` serves an immutable JSON object with version
  `nima-buyer-dossier-v1`, its label, the verified U3 readout and its SHA-256,
  the matching data-fitness assessment, the insight status, and original-page
  download references. The existing readout contract owns the metric, selected
  runs, cutoff, coverage and record-to-original pointers.
- `GET /v1/buyer-dossier/originals/{sha256}` downloads exact verified bytes
  for a digest in the snapshot. An unknown digest returns 404. Request URLs
  never supply a file path or a database query. Both routes reject query options.
- The singular routes serve the first configured entry. The browser selector
  uses `GET /v1/buyer-dossiers`, which returns ordered IDs and labels with
  version `nima-buyer-dossier-index-v1`. Each ID is the saved readout SHA-256.
  `GET /v1/buyer-dossiers/{id}` serves the same dossier shape and scoped links at
  `/v1/buyer-dossiers/{id}/originals/{sha256}`. A page that verifies in another
  dossier is available from the selected dossier only if it also verifies there.
- Preparation happens before listening. Reuse the private view’s existing
  verified preparation and its evidence bounds. A missing original or invalid
  assessment prevents startup. After startup, requests serve verified bytes
  from memory. Restart to reverify originals or select another cohort.
  A snapshot says nothing about present-day source freshness.

## Participant view, 2026-12-26

[ADR-0013](../decisions/0013-source-route-and-participant-view.md) changed the default. Without a
flag the routes serve `nima-buyer-dossier-shared-v1`: supplier numbers are hidden unless listed with
`--companies`, `originals` is empty and every original route returns 404. The contract above
describes the operator's view, served with `--show-private-data`.

The company list is a private 0600 file in a 0700 folder. An unreadable or invalid list stops startup:

```json
{"version": "nima-confirmed-companies-v1", "tax_numbers": ["123456789"]}
```

## Boundaries and verification

Run `uv run --frozen python -m nima serve-buyer-dossier --config /PRIVATE/view.json`
with `NIMA_DATABASE_URL` set to the existing restricted analytics reader.
One Uvicorn process binds to IPv4 loopback on port 8765 by default. FastAPI and
Uvicorn use the versions already locked for Prefect. The API accepts loopback
Host headers, sends no CORS headers and marks dossier/download responses
private and noncacheable. Links only expose originals from the configured
cohort, which may contain fields from other records on the same captured page.
Keep the service on a trusted local machine for this slice.

Verify byte parity with the existing readout and assessment, original checksum
and scope refusal, missing-input failure before bind, and an isolated PostgreSQL
reader fixture. Cover repeat requests, output bounds and no source HTTP.
Shared hosting, authentication, a general buyer directory and pagination belong to
later frontend and deployment work.
