# Spec: preserve historical U3 definition/profile verification

Status: **approved for implementation, 2026-11-29**, by the owner's “Yes continue”
in response to the implementation approval question. Module: `market-analytics`,
U3 historical verification prerequisite to metric promotion. No metric status,
source allowance, certification or release is approved by this instruction.

## Objective and confirmed problem

Subsequent registration authorized 2026-11-29: the owner explicitly approved the
six-point U3 definition review and synthetic example, provisionally pending real
examples. A second immutable reviewed profile/policy 1.1.0 is authorized, with
reviewed metadata for new U3 outputs and retained draft/1.0.0 historical outputs.
This is the separately reviewed registration anticipated below; it changes no
calculation, source scope, other-use policy or certification gate. The initial
legacy-only implementation is delivered through #248 on main `71bbc04`.

Keep existing buyer-participation reports, assessments, insights and view exports
verifiable when the active metric metadata eventually changes review status.
The owner has [passed the view correction's UAT](../verification/buyer-evidence-owner-uat.md).
Business-definition review and independent hand reconciliation remain separate.

Today `buyer_concentration.definition()` includes `status: draft` in its hash.
`contracts.acceptance.definition()` version 1.0.0 pins that hash. The U3 consumer
rebuilds the parent with the current provider and requires byte equality.
Changing status alone therefore changes the parent and policy identity.
A read-only in-memory probe confirmed both hypothetical reviewed/certified
changes produce different definition hashes and fail the current profile pin;
all non-status definition fields remain identical. No catalogue was promoted,
SQL connection opened or source requested by this probe.

Affected interfaces: [readout preparation](../../src/nima/analytics/buyer_readout.py),
[acceptance policy](../../src/nima/contracts/acceptance.py),
[U3 consumer](../../src/nima/dataops/buyer_acceptance.py),
[insight](../../src/nima/insights/buyer_participation.py), and the existing view.

## Proposed choice and alternatives

Use a small compiled, immutable set of exact U3 definition/policy pairs. The first
implementation supports only the existing draft pair. A future reviewed/certified
pair is a separate code-reviewed registration backed by actual governance records.
It cannot appear because an operator changes a report or configuration.

Retain status inside the legacy hash. Separating governance into attestations
outside metric identity is a possible future report-format design, but replacing
all four metric/report contracts is unnecessary for this U3 compatibility slice.
Rewriting historical reports or accepting any status with the same SQL hash is
rejected: both weaken the current explicit definition/policy bindings.

## Required behavior

1. Freeze the exact legacy definition bytes, SQL hash, policy metadata and their
   canonical encodings. Legacy U3 definition hash remains
   `756f73916ccc0bcb03e2975d5c7419e137fb9004fda72a9ed0eba717c0530e11`;
   SQL hash remains `dcc0586db13667925d2d080fbaa4bb7a9defa1282009697ccb38c9938272118c`;
   acceptance 1.0.0 hash remains
   `f0a50c1b405ed1a581022641f69d7fd272da85e2d5ab6c69ac4e83c46ef9ef06`.
   Store snapshots with the package; check them against the existing catalogue.
2. Resolve only registered complete tuples: report format, metric ID/definition
   hash, reference-SQL hash, policy ID/version/hash and source/normalizer profile.
   Parent-only verification must select an unambiguous registered pair; consumers
   of an assessment additionally require its exact matching policy binding.
   Unknown/forged/mixed pairs fail closed with bounded existing error conventions.
3. Safely read and resolve the supplied historical parent before reconstruction.
   Freshly rebuild using its registered definition/profile and retained evaluator,
   existing SQL parity check, cutoff and archive bindings. Require exact parent
   bytes and the supplied assessment's subject binding; never trust a saved pass.
   Preserve current read-only connection counts and verification of every original.
4. Retain the shared U3 calculation and provider ordering; do not copy arithmetic,
   SQL, selection or party grouping into the resolver. A later behavior change
   requires a new metric version and retained historical evaluator support.
5. Existing CLI/request formats and default draft exports remain unchanged.
   No `--certified`, arbitrary profile file, environment override or caller-built
   certificate is introduced. Trusted resolved profiles may flow internally
   through provider boundaries; production must still validate membership.
6. Keep legacy and active profiles distinguishable. Future registrations must
   preserve acceptance 1.0.0 and U1/U2/U4/citation behavior, metadata and hashes.
   A new U3 policy identity is explicit; never silently update the global policy
   or reinterpret an older assessment through the current one.
7. Legacy draft evidence remains draft and refuses approved insights. Any future
   certified path still needs ready data, a compatible registered pair, actual
   definition review/reconciliation records and the existing insight admission
   rules. Registration alone does not satisfy those gates.

## Structure, style and commands

Keep version snapshots/resolution within the existing semantics/contracts layers;
analytics/DataOps consume their public immutable values, and insights/views stay
consumers. No reverse dependency, new framework or generic plugin system. Choose
exact file/API names during the implementation plan, preserving public defaults.
Use Python 3.12+, frozen typed values, strict JSON/hash utilities and explicit
errors, following current preparation APIs. Do not duplicate private helpers.

Existing verification commands (requires the documented disposable local PG17):

```sh
uv run --frozen pytest tests/test_metric_catalogue.py tests/test_buyer_concentration.py
just check
just audit
```

The implementation must add focused compatibility tests before its changes.
Current source inspection/probe is not a passing compatibility implementation.

## Acceptance and boundaries

- Legacy reports and assessments reproduce byte-for-byte before/after a simulated
  active-metadata change, with unchanged results, witnesses, request/cohort hashes
  and original downloads. Preserve existing artifacts; publish new outputs only.
- Exercise the public readout → acceptance → insight → view chain on the retained
  16/77/32-observation scenarios through restricted SQL and an installed wheel.
  Verify retry/relocation and missing-original refusal. No verification cache.
- Test unknown definitions, forged statuses, wrong SQL/policy/source profiles,
  crossed parent/assessment pairs and damaged originals. Rejected mutations must
  prove exact membership and byte binding, not only error-format expectations.
- Fictional future-status fixtures may test pure resolution/composition in tests.
  They do not become production registrations. Real reviewed/certified end-to-end
  admission stays open until actual owner records and a compatible pair exist.
- No new source request, database migration, dependency, service, schedule,
  historical rewrite, metric arithmetic or U1/U2/U4 policy change. Rollback removes
  the additive compatibility path and restores defaults; originals stay intact.
- Run full gates/audit and exact-head CI, inspect reports and source bytes, retain
  100% new-module line/branch coverage and the unchanged architecture baseline.

## Owner decision

Approve or revise the compiled exact-pair approach before implementation planning.
This approval would authorize compatibility engineering, not a metric status move.
The [business checklist and hand reconciliation](../verification/u3-owner-review-packet.md)
still need the owner's actual results; no certificate or analyst observation is
created by accepting this architecture.
