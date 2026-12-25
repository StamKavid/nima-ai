# Security and threat model

Status: **draft for owner confirmation**, 2026-12-25. This page says what we protect,
from whom, and where extra caution is wasted. It describes the product as it exists: one
operator, one machine, read-only views on loopback.

## Report a vulnerability

Open a GitHub issue that says you have a security report and asks for a private channel.
Leave out the details, and do not include real source records or personal data.

## What we protect, most important first

1. **Integrity of the evidence.** If an original can change unnoticed, nothing else
   matters. Originals are archived by SHA-256 before parsing and are never rewritten.
2. **People in the data.** Public records can name individuals, and a sole trader's tax
   number identifies a person. Public does not mean free to republish.
3. **The operator's network identity.** Source sites must not receive the investigator's
   home or office IP. The recorded exception is the keyed GEMI Open Data API
   ([decision](sources/gemi-publicity-fallback.md)).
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
| Public contributors and pull requests | None until reviewed. CI on a pull request gets no secrets |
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
loopback, a second person can write data, or an AI model reads source text. Update this
page before any of those ships.

## Open gaps

- **Personal tax numbers.** Any nine-digit Greek supplier identifier can become a key and
  appear in the dossier, including a sole trader's. The owner decided on 2026-12-25 to mask
  sole traders before anyone else sees real data. Nothing masks them yet, and the rule for
  recognising one is not decided.
- **Branch protection.** `main` had no effective rules when checked on 2026-12-25.
- **Dependency advisories.** `orjson` 3.13.0, which arrives through Prefect, has four
  published advisories and no fixed release. The owner accepted a temporary exception on
  2026-12-25; its scope, review date and exit are in `CONSTRAINTS.md`.
- **Recovery targets.** Restores are proven. Acceptable data loss and downtime are not
  decided.
