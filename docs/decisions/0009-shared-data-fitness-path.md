# ADR-0009: One module owns the path from a report to a sealed fitness sidecar

## Status

Accepted by the owner, 2026-12-25 (architecture review, candidate 1).

## Context

Five acceptance modules (U1-U4 and citations) each carried their own copy of the same
sequence: validate the command, rebuild the report, compare exact bytes, check the policy
result and encode the sidecar. The copies had to agree, and nothing enforced it. Their
specs approved this on purpose, "no generic registry/framework", while each use was new.
One copy had already gone wrong: `assess-buyer` printed the draft policy's hash after the
reviewed U3 policy became the active one.

## Decision

`nima.dataops.data_fitness` owns that sequence, the closed error vocabulary, the check order
and the sidecar envelope. `nima.dataops.captured_report` owns the comparisons that U1-U4
share, between a KIMDIS report and its rebuilt cohort. A use module keeps its own facts,
counts, subject fields, wording and exception class, and calls those two.

They are plain functions. There is no registry, no base class to override and no plugin
lookup, so the specs' limit on frameworks still holds. The commands, the public names and
every sidecar byte are unchanged.

## Consequences

A rule about sealing is written and tested once. A sixth use supplies a `_facts` and a
`_state` function. A change to `data_fitness` affects every use, so it needs the tests of all
five.

Citations do not use `captured_report`: they read two sources and allow partial captures.
Buyer rebuilding alone turns an unexpected value error into a refusal. The others let it
propagate, and the citation history recorder depends on that to avoid recording a false
outcome. Rejected: one configurable `assess(use=...)` entry point, which would hide those
differences behind flags.
