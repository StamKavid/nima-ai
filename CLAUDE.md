@AGENTS.md

# Claude Code notes

The shared rules are in `AGENTS.md`, imported above. Keep the import: without it, Claude Code
reads this file and skips `AGENTS.md`. Put a rule that applies to every agent there, and use
this file only for Claude Code sessions and quick orientation.

## The project in brief

Nima turns Greek public procurement records into answers a reader can trace to the original.
The first user is the bids lead at a Greek SME. It is a Python 3.12 package (`src/nima`) with
PostgreSQL 17, self-hosted Prefect and a read-only local dossier. No metric is certified and no
v1.0 release gate has passed, so never describe a result as certified or the product as released.

## Where to look

| Question | File |
|---|---|
| What is live, next or parked | `tasks/plan.md`, then `tasks/todo.md` |
| Who it is for, what is in scope, how to word a claim | `docs/PRODUCT.md` |
| How a screen should look and behave | `docs/DESIGN.md` |
| What to protect, and where hardening is wasted | `docs/SECURITY.md` |
| Quality floor and checks | `CONSTRAINTS.md` |
| How the code is built, known debt, past pitfalls | `docs/maintainers-handbook.md` |
| Why something was decided | `docs/decisions/` |
| Metric definitions and their status | `docs/semantics/metric-catalogue.md` |
| Release evidence | `docs/roadmap/release-scorecard.md` |

`docs/history/` is an archive. Do not take current work or status from it.

## Commands

```bash
sh scripts/install-just.sh && export PATH="$PWD/.tools/bin:$PATH"
just setup                                  # locked dependencies and the secret scanner
just lint                                   # format and lint
just typecheck                              # strict mypy
uv run --frozen pytest tests/test_NAME.py   # one test file
just check                                  # full gate: lint, types, tests, build, security
just audit                                  # dependency advisories
```

- Database tests need `NIMA_TEST_DSN` pointing at a disposable PostgreSQL 17 named `nima_test`.
  The README's Development section has the Docker command. Migrations refuse other versions.
- The full suite takes 15 to 20 minutes in CI. While fixing something, run only the affected
  test files, then the full gate once before proposing a merge.
- `just check` does not cover the Docker egress tests or the Compose job. CI runs those.
- After changing dependencies, run `just container-lock` so the image lock matches `uv.lock`.

## In a cloud session

- `.agents/skills/` is not in Git, so it is missing from a fresh clone. If a skill named in
  `AGENTS.md` is unavailable, follow the working agreement there and say so.
- There is no pilot database, source archive or GEMI key here. Do not recreate them, and do not
  present fixture results as real-data evidence.
- Never start a request to KIMDIS, GEMI or Diavgeia without the owner's approval for that
  capture. A reachable host is not approval, and setting `NIMA_SOURCE_ROUTE` yourself is not either.
- The repository is public. Keep real names, tax numbers and source records out of commits,
  pull requests, issues and logs.
