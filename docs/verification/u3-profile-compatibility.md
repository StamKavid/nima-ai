# Historical U3 compatibility: implementation proof

Subsequent provisional owner review and the second profile registration are
recorded in [U3 reviewed-profile proof](u3-reviewed-profile.md). The legacy-only
implementation below is the completed #248 checkpoint; existing draft artifacts
and acceptance 1.0.0 remain unchanged.

Candidate prepared 2026-11-29 after owner approval of
[the exact-pair contract](../specs/SPEC-u3-profile-compatibility.md). #246 and #247
are on main `d98458a`. This record describes software proof, not certification.

## Implemented boundary

The contracts layer holds one immutable legacy profile. Its packaged metric/policy
snapshot and SQL bytes are hash-checked before use; decoded dictionaries are fresh
copies. The resolver requires exact metric/source/normalizer identity. Fresh SQL
cohort run profiles and any fresh assessment additionally require the matching
connector and policy identities. No user-configurable registration is provided.

The existing readout accepts a validated internal profile, reusing its version 1
calculation, SQL parity and archive verification. The U3 consumer resolves the saved
parent first, rebuilds it under that profile and requires byte equality. Its existing
counter/check mapping is retained. The shared version 1 policy engine uses frozen
metadata for this explicit U3 path; other callers keep their default behavior.
Public insight preparation also verifies the exact registered assessment pair.
Pure hypothetical certified composer fixtures are still tests, not registrations.

Only legacy draft is admitted. Unknown/forged definitions now fail before parent
reconstruction, rather than creating an unassessed sidecar. This deliberate change
is tested in saved-flag and unsupported-status cases. Real incomplete-run tests use
a well-shaped untrusted parent so the native completeness boundary remains exercised.
Corrupt policy output remains rejected; active-metadata drift is now a positive
historical-compatibility case and snapshot corruption is the refusal case.

## Observed verification

- Focused snapshot/resolver tests cover hashes, independent decoded copies,
  status/SQL/policy/source mismatches and corrupted/missing packaged resources.
  The new module reaches 100% line/branch coverage.
- A native read-only test changes active metric metadata, active reference-SQL
  selection and active policy metadata. The same stored parent produces identical
  assessment, insight and HTML bytes, with unchanged SQL state and a null answer.
- Existing two-connection/provider-count, original verification, status/refusal and
  archive failure tests are retained. An unregistered internal profile is rejected
  before cohort access. A hypothetical certified frame is rejected by the public
  insight path. Crossed fresh metadata cannot be attached to the saved parent.
- The installed wheel is exercised on retained 16/77/32-observation scenarios
  after native restores. Whole HTML hashes equal the pre-change UAT exports in all
  three cases, including active-metadata drift. CLI/library parity, retry/mtime,
  relocated archives, missing-original refusal and unchanged SQL/parent snapshots
  pass. Owned scratch databases/roles are removed. Locked dependencies are reused;
  this is not a clean-host dependency installation.

Private detailed receipts, dumps and source evidence remain outside Git. Actual
mutation, full-gate/audit and exact-head hosted reports belong in the delivery PR;
they are not inferred from the focused proof above. No new source request,
schedule, database migration, dependency or historical rewrite is introduced.

## Still required

Actual definition review, hand reconciliation and owner sign-off precede any
reviewed/certified registration. Real certified end-to-end admission is unproven.
The view's owner UAT is not an independent timed analyst study. Other source,
operating and release acceptance gates remain unchanged.
