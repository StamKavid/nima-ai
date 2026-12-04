# GEMI coverage baseline for the retained KIMDIS cohort

Audit date 4 December 2026. Scope is the same selected KIMDIS contract capture
used in the [citation reconciliation](retained-citation-reconciliation.md).
The audit rechecked the 23 committed KIMDIS page hashes against the saved readout,
normalized those pages, and evaluated supplier occurrences with
`registry-comparison-v3`. Original and relocated archives produced identical
results. The audit made zero source requests.

| Measure | Count |
|---|---:|
| KIMDIS contract publications with reported suppliers | 1,118 |
| Reported supplier occurrences | 1,157 |
| Occurrences eligible for reported identifier comparison | 1,140 |
| Distinct eligible reported ΑΦΜ values | 819 |
| Occurrences unassessed due to identifier format | 13 |
| Occurrences unassessed due to reported country | 4 |
| Eligible identifiers with no candidate in the selected retained evidence | 819 |

The audit found no usable authenticated GEMI profile or AFM search archive in
the available workspace. The retained Swagger trial returned HTTP 401 and was
excluded after checking its body hash. The documented [authenticated pilot](gemi-afm-l6.md)
remains evidence of source behavior. The originals from that pilot are needed
to compare its registrations with this cohort. Registry agreement and ambiguity
rates remain unmeasured. An eligible identifier is a syntactically supported
source assertion and does not establish a legal company identity.

## Next admission check

1. Copy the completed authenticated GEMI collector archives and their run IDs
   into private storage and verify each against its original manifest and body.
   Use the existing [GEMI archive and import procedures](../sources/gemi-persistence.md).
2. Compare the verified observations against the eligible identifiers. Count
   each distinct reported identifier once. Preserve branch flags and distinct
   registry numbers and distinguish an unqueried identifier from a recorded
   `not_found_at_observation` response. Review any competing head offices or
   changed reported identifier before serving a registry profile.
3. If retained archives still have no overlap, scope at most three confirmed
   legal-entity identifiers for a later approved lookup using the official API.
   Keep the results and field pointers private. Record coverage and ambiguity at
   the selected-cohort level before widening the sample.

The normalized profile, ΑΦΜ search, exact comparison and branch handling passed
180 focused tests in this checkpoint. The private census carries the source
record pointers and reported identifiers. Only aggregate counts enter Git.
