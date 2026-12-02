# Private buyer dossier pilot access

## Objective

Let a small group of invited analysts use the existing browser dossier from
their own computers. Keep the application, PostgreSQL and verified originals
on an operator-managed Linux host. The app binds to `127.0.0.1:8765` and uses
the existing restricted analytics reader. Begin with the fictional rehearsal.
Real evidence requires a separate review of which captures and downloads can
be shared with which participants.

## Access boundary

Use a dedicated OpenSSH listener on a private host interface. Each participant
uses an individual Linux account in the `nima-pilot` group and a separate SSH
key. The listener authenticates public keys and permits local TCP forwarding
to exactly `127.0.0.1:8765`. It denies shell and subsystem sessions, remote
forwarding, Unix-socket forwarding, agent forwarding and X11. Client browsers
connect to their own local forwarding port. Verify the server host key through
a separate trusted channel.

The configured cohort is the access scope for every admitted participant.
The app has a shared read-only snapshot and no per-user dataset permissions.
A user can retain evidence already downloaded. OpenSSH logs connection and
key metadata. It does not record which publication a participant inspected.
The host operator and local processes are trusted, including with direct
access to loopback. Keep the WSL ingestion pilot and its proxy credentials
outside this serving host unless an explicit host plan says otherwise.

The configuration in `infra/dossier/sshd_config` defaults to loopback. A
host operator provisions the separate listener, its host key and each
individual authorized-key file. Apply platform account policy and firewall
rules before changing the bind to the selected private interface. The
existing SSH administration service stays separate.

## Readiness and rollback

- Confirm the chosen app port accepts only local connections. On the pilot
  listener, verify an invited key can tunnel the dossier and an unrelated key
  fails. Verify shell sessions and forwarding to any other port fail.
- Revoke a participant by removing their key and terminating their existing
  pilot SSH connections. Check a fresh connection using their old key fails.
- To withdraw the pilot, stop the dedicated SSH listener and its connections,
  then stop the dossier app. Preserve the private SQL and archive backup.
- Observe the fictional browser task before admitting real data. Complete a
  restore drill with the selected off-host destination before making the
  hosted pilot dependent on this machine.

No host, network provider, accounts, authorized keys or investigator access
are created by adding the template. The host and backup destination need
owner selection before deployment.
