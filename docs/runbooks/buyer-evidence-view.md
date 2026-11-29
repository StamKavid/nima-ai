# Private buyer-to-original evidence view

The [approved bounded view](../specs/SPEC-buyer-evidence-view.md) exports a single
offline HTML file: saved buyer/cohort → supplier group → contributing publication
→ selected observation → exact original page. It needs no server or browser
credential. Opening it performs no fresh database, archive or source verification.

## Export

Use existing U3 requests and content-named reports. Set `NIMA_DATABASE_URL` to
the restricted analytics reader through the environment. Create a private config
(directory 0700, file 0600), replacing the example paths and `READOUT_SHA256`:

```json
{
  "version": "nima-buyer-evidence-view-request-v1",
  "entries": [
    {
      "label": "Selected buyer / captured window",
      "request_path": "/PRIVATE/buyer-request.json",
      "report_path": "/PRIVATE/READOUT_SHA256.json"
    }
  ]
}
```

```sh
uv run --frozen python -m nima analytics buyer-evidence-view \
  --config /PRIVATE/buyer-view.json --output-dir /PRIVATE/views
```

Stdout reports `artifact_sha256` and ordered `entry_states`. The output is
`<artifact_sha256>.html`, mode 0600 in a 0700 directory with a private `.gitignore`.
Identical inputs produce identical bytes; retry preserves the file and mtime.
Every export freshly verifies through the existing provider; missing originals
cannot reuse an earlier pass. Either entry failing prevents a new partial view.

Exit 0 means the view was generated, including draft/limited entries; 2 means
invalid input, 1 a fixed operational failure, and 130 interruption. Terminal
failures disclose no source values, paths, credentials or driver details.

## Interpretation and evidence

- **Descriptive readout:** provider-order groups, all ties, exact fractions and
  unresolved/partial publications. Joint eligible-group counts overlap. The
  denominator counts publications with an eligible reported Greek identifier.
  It establishes no money, market share, legal identity or lifecycle count.
- **Data fitness:** independent `ready`/`limited`/other assessment state. Ready
  data does not certify a draft or reviewed metric. All insight refusal reasons remain visible.
- **Insight decision:** current draft/reviewed definitions yield `review_required` or
  `insufficient_evidence`, with a null answer. Certified positive composition is
  tested only with a clearly fictional compatible profile; real admission is open.
- **Evidence trail:** only provider-selected observations become contributing
  witnesses. Run/page/version/hash and JSON pointer are inspectable. Exact parent,
  assessment and insight files retain the other observations and policy metadata.
- **Original page:** bytes are embedded once per digest and downloaded unchanged.
  **View original page** opens readable fields for the selected record, using the
  observation's JSON pointer. Source keys and Greek text remain unchanged; numbers
  retain their source precision, and nested sections can be expanded. Formatting
  adds no analytical interpretation or certification. Expand **Exact source
  response (JSON)** for the complete unmodified page. An unsupported/deep record
  has a visible readable-view limitation; exact evidence remains accessible.
  **All archived response pages** opens a complete page without selecting a record.
  Browser JSON number parsing never touches original identifiers or money. Keep
  the HTML private: it contains original responses. Original downloads use `.body`
  for raw HTTP response bytes; generated reports use `.json`.

The insight label is **Insight status: review required** (spaces, not underscores),
repeated beside the cohort's trust badges. Limited cases say **insufficient
evidence**. Machine-readable statuses remain `review_required` and
`insufficient_evidence`. Presentation does not promote a metric.

For local UAT: save the generated HTML, open it directly in Chrome/Firefox and
confirm `file://` in the address bar. Follow supplier → publication → **View
original page**; inspect field/value sections and expand nested values. Expand
**Exact source response (JSON)**, download the original and compare its SHA-256
with the displayed hash. Confirm another publication replaces the readable fields.
Reload offline and repeat. Check keyboard/mobile use, the visible draft status
and the limited case's refusal. Record browser/OS and each actual result; an
informal owner check does not replace metric review or an independent analyst study.

Entries retain independent snapshots; their numbers are not added and no shared
transaction or comparable time series is claimed. Source freshness stays what
the parent reports. [Source meanings and analytical choices](../semantics/u3-source-mapping.md)
remain distinct; the view does not promote the metric.

## Bounds and implementation

Historical U3 reports are resolved through the compiled legacy definition/policy
pair before reconstruction. The packaged metric, policy and SQL snapshots have
pinned hashes; each export still rechecks SQL parity and actual original bytes.
Changing active metadata does not relabel an old draft report or invalidate its
registered verification path. Readout/default CLI arguments are unchanged.

The legacy draft (policy 1.0.0) and provisionally reviewed (U3 policy 1.1.0) pairs
are registered. New U3 readouts use the reviewed definition; saved draft parents
retain their original bytes, labels and policy. The owner's definition approval
does not attest a real-data hand tally. Certified profiles are not registered.
Unregistered statuses, SQL hashes,
source versions or crossed policy bindings return fixed contract errors; editing a
saved report cannot certify it. Unsupported definitions no longer produce a
`not_assessed` sidecar. No operator profile file, certification flag or policy
override exists. Keep historical files; future registrations need separate
review/reconciliation records and a reviewed code change. See the
[compatibility proof](../verification/u3-profile-compatibility.md).

Closed configuration is at most 16 KiB, with 1–2 distinct labels/selections and
absolute safe request/report paths. Unknown/duplicate fields and duplicate
subjects are refused. Aggregate source-page observations are capped at 500 and
verified pages at 32, counting each entry budget even if shared. Unique raw bytes
are at most 8 MiB; final HTML at most 16 MiB. Per-entry admission limits also
apply. The export refuses overflow instead of truncating evidence or supplier rows.

Preparation calls the public insight provider once per entry, retaining its two
existing read-only SQL connections. No query, metric or revision calculation is
added. Original embedding repeats public descriptor-based recovery after the
fresh provider. Publication reuses the existing no-clobber writer. No dependency,
migration, service, profile, source request or schedule is added.

Fixed packaged assets use CSP hashes. Source text is escaped or assigned through
text nodes; downloads use base64 bytes and metadata escapes script terminators.
CSP blocks document network requests, objects and frames. JavaScript navigates
prepared content and downloads bytes; it performs no metric arithmetic or joins.

## Verification and remaining acceptance

Focused tests cover restricted SQL, exact bytes, entry states, bindings, retry,
relocation, disappearing evidence, old/future observations, actual 500/501
admission and publication failures. The new view Python modules reach 100%
line/branch coverage. Actual mutation, installed-wheel, retained-source, full-gate
and hosted results are recorded in the delivery PR.

The explicit browser checker uses existing Playwright and sandboxed Chromium;
it is not a skipped pytest test. After setting `NIMA_TEST_DSN` to the disposable
local PostgreSQL 17 `nima_test` server, generate fixtures without private data:

```sh
uv run --frozen python -m tests.buyer_view_fixtures /PRIVATE/browser-fixtures
unshare --user --map-current-user --net -- \
  .venv/bin/python -m tests.buyer_view_browser \
  /PRIVATE/browser-fixtures/browser-fixtures.private.json /PRIVATE/browser-proof
```

The generator refuses non-local/base-database configurations, creates only its
UUID-named scratch database and removes it and its temporary reader roles. Use
a new private output directory; fixture generation never fetches source data.

It checks keyboard/mobile use, exact downloads, large identifiers, empty/limited/
hostile states, CSP tamper refusal and no external page requests. The managed
cloud browser blocks direct `file://` navigation, so interaction proof loads the
exact export through `set_content`. Local file opening remains an operator-browser
check. Automation is not human reconciliation, certification or an observed
analyst task; use the existing [task protocol](../product/buyer-evidence-task-protocol.md).

Browser references checked: [CSP hashes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/script-src#unsafe_inline_script),
[binary Blob downloads](https://developer.mozilla.org/en-US/docs/Web/API/Blob#creating_a_url_representing_the_contents_of_a_typed_array)
and the installed Playwright binding/runtime namespace/seccomp sandbox report.
