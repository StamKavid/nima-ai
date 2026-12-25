# Design principles

Status: **draft for owner confirmation**, 2026-12-25. Applies to every user-facing
surface. The current buyer dossier is a validation surface, and a substantial redesign
is expected ([owner direction](product/backend-first-and-relationship-exploration.md)).
The principles below should survive that redesign.

## Principles

1. **Start from the question.** Search comes first. Overview, Activity and Connections
   orient the user. Record detail appears in context when asked for.
2. **Evidence is one step away.** Any count leads to its contributing records, and each
   record leads to its original. Going back keeps the user's selection.
3. **Trust states are content.** Show fitness, freshness and review status in words,
   next to the result they qualify. Do not rely on colour alone.
4. **Explain overlap where it occurs.** When a joint publication counts for several
   suppliers, say so beside the table.
5. **Greek text is shown as published.** Search may normalise accents and case. Display
   never does.
6. **One result, several views.** A list and a map show the same returned relationships.
   The browser presents metrics and never calculates them.
7. **Empty, limited, failed and loading are different states**, each with its own words.
8. **Plain language.** Use the terms in the [glossary](../GLOSSARY.md). Keep internal
   identifiers and policy names out of primary labels.

## Visual identity

Geologica type and the Threaded Bracket mark, on a paper ground with ink text and a red
thread as the accent. The working tokens are in
[`dossier.css`](../src/nima/views/assets/dossier.css). Reuse them until the redesign.

## Quality floor

- Works by keyboard, with visible focus and headings in order.
- Readable at 390 px wide with no sideways page scroll.
- Source strings are inserted as text, never as HTML.
- Pages load no third-party assets, scripts or analytics.

## Open question for the owner

The interface is in English while the first user works in Greek. Decide the interface
language before the first observed session.
