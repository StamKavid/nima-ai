# Buyer dossier rehearsal

This is a fictional-data rehearsal of the buyer-to-evidence task. Use it for
the first walkthrough while the live WSL collection runs independently. It
creates a disposable PostgreSQL 17 cluster on a private Unix socket, seeds two
fictional cohorts, and serves the real dossier app on loopback using the
restricted analytics reader. It uses no source or proxy credentials.

## Start

From a separate Nima checkout on Ubuntu or WSL as a regular user, run:

```bash
bash scripts/start-buyer-dossier-uat.sh
```

Once Uvicorn reports that it is listening, open `http://127.0.0.1:8766/` in
a browser. The terminal prints the folder
containing the two raw JSON files for the comparison task. Keep the terminal
open until the rehearsal is complete. Ctrl+C stops the app and removes its
scratch database and files. If port 8766 is occupied, pass another port as the
script's first argument.

## Tasks to give the participant

Use two tasks. Start the timer when the participant sees the task and can
use the assigned interface. Stop when they give their answer or say they are
blocked.

- **Works** — In the Fictional Works dossier, find supplier `111111111`.
  Report its publication count. Open the original page for publication
  `W-A` and confirm the reference in the original. Record the JSON location.
- **Services** — In the Fictional Services dossier, find supplier
  `444444444`. Report its publication count. Open the original page for
  publication `S-B` and confirm the reference in the original. Record the
  JSON location.

Use **Download original JSON** beside the contributing record. Open the
downloaded `.body` file in a text editor. It contains the exact original
JSON bytes. Ask the participant which captured publications enter the
count and why the joint record can appear under two suppliers. Record
whether they noticed **Review required** without a prompt.

For the manual baseline, provide the corresponding `works-original.json` or
`services-original.json` file from the printed directory. Allow the same
editor and text search tools the participant normally uses. Ask the same
question and accept a record index in the `content` array as its location.
Give each participant one task in the browser and the other via the baseline.
Alternate task and interface order across participants. Record prior exposure
to Nima or to either answer before interpreting the times.

## Facilitator key and private notes

Keep the key out of the participant instructions. Works has 2 matching
publications and `W-A` is at `/content/0`. Services has 2 matching
publications and `S-B` is at `/content/1`. Record a pass only when the
participant gives the correct count, reference and location and inspects
the original. Record assistance and the point of confusion separately.

| Participant code | Task | Interface and order | Pass, blocked, or assisted | Seconds | First confusion | Prior exposure |
|---|---|---|---|---|---|---|
| | | | | | | |

Keep individual notes private. This rehearsal exercises the browser workflow
and prepares a manual comparison. Real-source reconciliation and observed
sessions with consenting analysts are still release work.
