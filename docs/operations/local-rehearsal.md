# One-computer performance and restore rehearsal

Use this smoke rehearsal to measure the pilot on the computer that will run
Nima. It uses synthetic records and a disposable PostgreSQL 17 cluster bound to
a private Unix socket. The script ignores inherited PostgreSQL connection
settings. Run it as a regular user on Linux, macOS or inside WSL.

Install `uv` and PostgreSQL 17, including the server and command-line tools.
Add the PostgreSQL 17 binary directory to `PATH`. Check that all four commands
report version 17 before running the rehearsal.

```sh
initdb --version
pg_ctl --version
pg_dump --version
pg_restore --version
```

From the Nima checkout, run the following. Choose a new output folder outside
the checkout. If the folder already exists, pick another name.

```sh
uv run --frozen python -m scripts.local_rehearsal \
  --output-dir "$HOME/nima-rehearsal-1"
```

The script times normalization of 100,000 synthetic records. It separately
archives and projects a 100-record cohort with a known leading supplier count
of 60. Three waves of ten concurrent restricted-role readouts must agree
byte for byte with that cohort's reference report.

The restore step loads a native dump into a second, empty database in the
scratch cluster, copies the synthetic originals to a new location, recreates
the read grants and regenerates the report. Success requires identical report
bytes. The scratch cluster is stopped and removed after the rehearsal. The
private output folder retains `summary.json`, the dump, both archive folders,
the report and a PostgreSQL log.

Use `summary.json` for a local baseline. The normalization workload measures
parsing and normalization only. The concurrent run measures full evidence
readout on the 100-record fixture. The release-sized persisted dataset, bounded
summary target and separate-host recovery remain separate proofs.
