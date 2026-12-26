# ADR-0013: A stated network route, and a participant view without personal numbers

## Status

Accepted by the owner's instruction to resolve the two gaps, 2026-12-26. The choices below are the
implementer's and can be changed before merge.

## Context

Two rules in the [security model](../SECURITY.md) were written down but not enforced:

- Sources must not see the operator's home or office address. Only the seven-day KIMDIS pilot
  required a proxy. Every other collection command used whatever connection the machine had.
- A sole trader's tax number must be hidden before anyone else sees real data. The dossier showed
  every number, and its original downloads repeat them along with the rest of the archived page.

No tax authority or OECD page we found says how to recognise a sole trader from the number.

## Decision

**Route.** A run that may contact a source needs exactly one of:

- `NIMA_SOURCE_PROXY_URL`: an HTTP proxy. Environment routing, redirects and retries are off.
- `NIMA_SOURCE_ROUTE=approved-host`: the operator states that this machine's own connection may be
  seen by a source, for example on a rented server.

Neither, both or any other value stops with `source_route_required`, before an archive or a
workflow execution is used. A completed run can still be resumed, with no route and no requests.
The seven-day pilot keeps its own setting. The rule covers GEMI too: using its waiver means
stating the route.

**Participant view.** `serve-buyer-dossier` now hides more by default:

- Each supplier is "Supplier 1", "Supplier 2" and so on, unless its number is in a private list the
  operator passes with `--companies`.
- Original files are not offered. The page gives the KIMDIS reference to look up instead.
- The response is built from named fields, so a field added to a readout later stays private.
- `--show-private-data` gives the operator the previous view, byte for byte.

## Consequences

- Existing scripts must set a route, and the operator must add a flag to open originals.
- The code cannot check that an approved host really is remote. That remains the operator's word.
- We do not decide who is a sole trader. A number left off the list stays hidden, so a mistake
  hides a company instead of exposing a person.
- A participant cannot open the archived original. They can only check the public record, which may
  have changed since the capture.
- The offline HTML export and the JSON reports still hold everything. They are for the operator.
