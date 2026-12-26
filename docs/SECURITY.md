# Security and threat model

Status: **draft for owner confirmation**, updated 2026-12-26 and checked against `main` at
`0eb98ba`. This page says what we protect, from whom, and where extra caution is wasted. It
describes the product as it exists: one operator, self-hosted, with read-only views on loopback.

## Report a vulnerability

Open a GitHub issue that says you have a security report and asks for a private channel.
Leave out the details, and do not include real source records or personal data.

Only the current `main` branch gets fixes. The package is `0.0.1` and nothing has been released.

## What we protect, most important first

1. **Integrity of the evidence.** If an original can change unnoticed, nothing else
   matters. Originals are archived by SHA-256 before parsing and are never rewritten.
2. **People in the data.** Public records can name individuals, and a sole trader's tax
   number identifies a person. Public does not mean free to republish.
3. **The operator's network identity.** Source sites must not receive the investigator's
   home or office IP. The owner has waived this only for the keyed GEMI Open Data API, for
   its smoke test and bounded pilot ([decision](sources/gemi-publicity-fallback.md)), and for
   the [KIMDIS captures of 2026-11-20](semantics/date-format-measurements.md#capture-provenance).
4. **Credentials.** The GEMI key, proxy credentials and database URLs.
5. **Honest conclusions.** A result that looks certified when it is not is a security
   failure here, because it can harm a named company.

## Who we trust

| Party | Trust |
|---|---|
| The operator and their OS account | Full. They can read everything and run any command |
| Source websites and APIs | None for content. Responses can be malformed, oversized or hostile |
| Text inside source records | None. It is data, never markup and never instructions to an agent |
| Pilot participants | May see the whole configured cohort and keep what they download |
| Public contributors and pull requests | None until reviewed. The CI workflow uses no repository secrets and a read-only token |
| Coding agents | May edit code and open draft PRs. May not merge, deploy, start source requests or change gates without the owner |

## Always hold these lines

- Archive before parsing. Keep the bounds on bytes, time, attempts and rate.
- Send requests only to declared `https` endpoints, without following redirects.
- When a source refuses a request, stop. Never switch route or channel to get around it.
- Serve on loopback. Wider access goes through the
  [SSH tunnel design](specs/SPEC-private-dossier-pilot.md) and needs owner approval.
- Give each runtime job its narrow database role
  ([access audit](operations/access-audit.md)). Never let user input become SQL or a path.
- Keep source data, reports, keys and databases outside Git. Keep keys, source values and
  private paths out of logs and error messages.

## Where each line is enforced

Check here before adding a control. It may already exist.

| Line | Enforced by | What it does not cover |
|---|---|---|
| Bounded, archived requests | [`transport.py`](../src/nima/ingestion/transport.py): one exchange for every source, no redirects, a byte limit and a run deadline | Which network the request leaves from |
| Evidence is not rewritten | Database triggers reject UPDATE, DELETE and TRUNCATE on evidence tables | A database superuser, who can disable a trigger |
| Narrow roles | `dataops access-grants` prints the grants, `dataops access-audit` checks them | Passwords, `pg_hba.conf` and network exposure |
| Local dossier | [`dossier.py`](../src/nima/views/dossier.py): binds to `127.0.0.1`, accepts loopback Host headers only, same-origin content policy, no caching | Other programs on the same machine |
| No secrets or known advisories | Gitleaks, Bandit and `pip-audit` in CI | A compromised package with no advisory yet |

Branch cleanup is the one workflow with a write token. It runs after a merge or by hand, and
checks out `main`, never the pull request's code.

## Where extra caution is not needed

Without these limits, reviews drift into defending against things that cannot happen here.

- **An attacker with the operator's account.** They already have everything. Do not add
  encryption, signing or tamper checks aimed at them.
- **Login, sessions, CSRF tokens or per-user permissions** on the loopback dossier. It is
  read-only and has one shared snapshot.
- **High availability or denial-of-service defence.** Existing limits are enough. A
  restart is an acceptable recovery.
- **Re-validating our own typed values** between internal functions. Validate where data
  enters: network, files, database rows and command-line input. Keep the existing SQL
  parity and saved-byte comparisons, which detect wrong results.
- **Secrecy of the code or metric definitions.** They are public on purpose.

## This model changes when

Real evidence is shown to someone other than the operator, the app listens beyond
loopback, collection moves to a rented server, a second person can write data, or an AI model
reads source text. Update this page before any of those ships.

## Open gaps

| Gap | Today | Closes when |
|---|---|---|
| **Personal tax numbers** (E5) | Any nine-digit Greek supplier number can appear in the dossier and reports, including a sole trader's. The owner decided on 2026-12-25 to mask sole traders before anyone else sees real data. Nothing masks them yet | The owner sets the rule for recognising a sole trader, and it is built |
| **Originals carry the same data** | The dossier offers each archived page as a download, byte for byte. Masking the screen would not mask that file | The masking work decides what a participant may download |
| **Network route is not enforced everywhere** | Only the seven-day KIMDIS pilot refuses to run without a proxy. `nima ingest`, `runs resume` and other workflows use whatever connection the machine has | The operator runs them from an approved remote connection, or the code requires one |
| **Branch protection** (M2) | GitHub reported no rules for `main` or `dev` on 2026-12-26, so a failing check does not block a merge | GitHub reports rules that apply to `main` |
| **Private vulnerability reports** | GitHub's private reporting is off (checked 2026-12-26), so a reporter has to ask in public first | The owner turns it on, and the reporting section above changes to match |
| **Recovery targets** (M3) | Restores are proven for KIMDIS and Diavgeia evidence. Acceptable data loss, downtime and retention are not decided | The targets are written down and a restore meets them |

IDs refer to the [delivery plan](../tasks/plan.md).
