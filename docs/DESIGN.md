# Design principles

Status: **draft for owner confirmation**, updated 2026-12-26. Applies to every user-facing
surface. The current screens are for validation, and a substantial redesign
is expected ([owner direction](product/backend-first-and-relationship-exploration.md)).
The principles should survive that redesign. The values under "Visual identity" may not.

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
8. **Plain language.** Use the terms in the [glossary](../GLOSSARY.md) and the wording table in
   [PRODUCT.md](PRODUCT.md#how-to-word-a-claim). Keep internal identifiers and policy names out
   of primary labels.

## Surfaces today

| Surface | Files | State |
|---|---|---|
| Buyer dossier, served on loopback | [`dossier.html`](../src/nima/views/assets/dossier.html), `dossier.css`, `dossier.js` | The reference for new work |
| Offline evidence export, one HTML file | [`view.html`](../src/nima/views/assets/view.html), `view.css`, `view.js`, `entry.html` | Older green look and system font. Do not copy its styling |

Company search, Overview, Activity and Connections are designed but not built. The dossier's
only search is a filter on reported supplier numbers.

## Visual identity

Geologica type and the Threaded Bracket mark, on a paper ground with ink text and a red
thread as the accent. The source of truth is [`dossier.css`](../src/nima/views/assets/dossier.css).
Reuse its tokens and do not add new colours before the redesign. The theme is light only.

| Token | Value | Use for | Contrast on paper |
|---|---|---|---|
| `--paper` | `#f5f1e8` | Page ground, text on ink | |
| `--surface` | `#fdfbf6` | Panels and inputs | |
| `--selected` | `#e8dfcd` | Selected row, evidence heading | |
| `--ink` | `#26344f` | Text, masthead, strong rules | 11.0 |
| `--muted` | `#4a5160` | Labels and supporting text | 7.1 |
| `--red` | `#ab3f35` | Insight status, joint label, focus ring, link hover | 5.3 |
| `--thread-on-ink` | `#fab7a0` | The thread in the mark, on ink only | 7.3 on ink |
| `--line` | `#c9c0af` | Dividers only. Too faint to carry meaning | 1.6 |

- Red draws attention to a state. It does not mean wrongdoing, so never use it to mark a company.
- Use tabular figures for counts and align them right.
- Depth comes from rules and ground colour. There are no shadows, gradients or animation.

## Patterns to reuse

- **Status block.** A small label above a plain-word value, such as "Data fitness: Ready".
- **Coverage line.** Included out of total first, then what was excluded, before any table.
- **List and evidence.** Choosing a row fills the records panel beside it. A selected row has a
  ground colour, an edge bar and an underline.
- **Record.** Source ID, joint label if it applies, location in the original, download link and
  observation time.
- **Messages.** Say what happened and what to do next: "The buyer dossier could not be loaded.
  Reload to try again."

## Quality floor

- Works by keyboard, with visible focus and headings in order.
- Text contrast is at least 4.5 to 1. Input borders and focus rings are at least 3 to 1.
- Readable at 390 px wide with no sideways page scroll.
- Touch targets are at least 44 px high for record links and row buttons on touch screens.
- Source strings are inserted as text, never as HTML.
- Pages load no third-party assets, scripts or analytics.

On 2026-12-26 both surfaces were opened in Chromium with the fictional cohorts. Neither
scrolled sideways at 390 or 320 px. In the dossier, every tab stop showed a focus ring and no
request left the local origin. This was not a full accessibility audit.

## Known gaps

- Suppliers have no names. The operator sees tax numbers, and a participant sees "Supplier 1"
  unless the number is confirmed as a company's.
- Observation times in the records list are raw timestamps, unlike the cutoff in the header.
- The export has text as small as 8 px (7 px on a phone) and shows internal reason codes such as `data_limited`.
- `--flax` is defined in `dossier.css` and not used.

## Open question for the owner

The interface is in English while the first user works in Greek. Decide the interface
language before the first observed session.
