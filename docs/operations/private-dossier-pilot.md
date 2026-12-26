# Pilot access over an SSH tunnel

Use this runbook after choosing a Linux host on a private network that the
invited participants can reach. The [access specification](../specs/SPEC-private-dossier-pilot.md)
defines the data and account boundaries. Start with the fictional rehearsal
before selecting real evidence for anyone outside the operator account.

## One-computer rehearsal

In Ubuntu WSL, from a current checkout on the Linux filesystem, run:

```bash
bash scripts/rehearse-dossier-ssh.sh
```

Use a regular Ubuntu account with sudo access, PostgreSQL 17, uv and the
Ubuntu OpenSSH server package. The rehearsal needs local ports 2222, 8765
and 8766. It creates a temporary system account, group, SSH listener,
keys and fictional database. It checks access through the tunnel, closes
the connection, deletes the approved key and verifies that the key cannot
connect again while the fictional service remains healthy. The SSH and
dossier listeners bind to loopback. The script prints the access result
before cleanup, then reports whether it removed the temporary resources.
If either step fails, follow the private log path it prints. The SSH daemon may create its standard `/run/sshd`
runtime directory when missing.

For participant access, repeat the checks below on the actual private
pilot host using its own account policy and firewall.

## Operator setup

1. Place the [dedicated SSH configuration](../../infra/dossier/sshd_config)
   at `/etc/nima-dossier/sshd_config`. Keep the template on loopback for local
   verification. Select an approved private address and restrict port 2222 to
   the pilot network before client access. Keep the existing administration
   SSH service separate.
2. Generate a dedicated ED25519 host key at the configured path with
   owner-only private-key permissions. Provision a separate account for each
   invited participant and put it in `nima-pilot`. Configure the normal admin
   SSH service to deny this group. Each pilot account has one or more
   individually approved public keys in its dedicated authorized-key file
   under `/etc/nima-dossier/authorized_keys`. On Linux, use root ownership
   and mode `0755` for `/etc/nima-dossier` and its `authorized_keys`
   directory, and root ownership and mode `0644` for each public-key file.
   OpenSSH reads the key file as the pilot account. The account needs to
   traverse the directories and read the file, while only root can change
   the approved keys. Keep the SSH host private key at mode `0600`.
3. Start the dossier on the same host at `127.0.0.1:8765`. For the fictional
   case, use `bash scripts/start-buyer-dossier-uat.sh 8765`. Real data use the
   existing restricted reader and private cohort configuration. Never pass
   `--show-private-data` here. To name companies, list their tax numbers in a private file and
   pass `--companies` ([format](../specs/SPEC-buyer-dossier-api.md#participant-view-2026-12-26)).
   List a number only after checking that it belongs to a company. Confirm
   PostgreSQL and archives have no network listener for participants.
4. As the host administrator, validate OpenSSH and start the dedicated
   foreground listener for the initial rehearsal.

```bash
sudo /usr/sbin/sshd -t -f /etc/nima-dossier/sshd_config
sudo bash scripts/check-dossier-ssh-profile.sh \
  /etc/nima-dossier/sshd_config PILOT_USER CLIENT_IPV4 LISTENER_IPV4
sudo /usr/sbin/sshd -D -e -f /etc/nima-dossier/sshd_config
```

Supply the intended pilot account and its actual client and listener
addresses. Repeat for each pilot account and any source address used by a
Match rule. The checker validates the effective settings before listener
startup. The connection tests below verify the host's actual account and
key-file behavior. Use a separate service unit for supervised operation.

## Participant connection

Provide the server's public host key and fingerprint through a trusted channel.
The participant verifies the fingerprint and installs the pinned host key
in their SSH known-hosts file. Replace `PILOT_USER`, `PRIVATE_HOST` and
the identity path below with the assigned account, address and local key.

```bash
ssh -N -o ExitOnForwardFailure=yes -o StrictHostKeyChecking=yes \
  -i /PATH/TO/PILOT_KEY -p 2222 \
  -L 127.0.0.1:8766:127.0.0.1:8765 PILOT_USER@PRIVATE_HOST
```

Open `http://127.0.0.1:8766/` in the browser while that command is running.
The browser's local connection goes through the encrypted SSH tunnel. The
dossier remains read-only and offers no original files. What a participant sees can
still be copied, so the operator approves which data the cohort contains.

## Verify and revoke

Check that the invited key can open the dossier while an unrelated key
cannot authenticate. Check that the invited account cannot request a shell
or forward to a different port or Unix socket. Confirm that terminating a
session and removing its authorized key prevents a fresh connection.

For one participant, remove the key and stop the corresponding active pilot
SSH connection. For the entire pilot, stop the dedicated listener and its
connections, then stop the dossier app. In both cases verify the client can no
longer open the dossier. For the fictional rehearsal, also verify that an
expired pilot account with an approved key cannot connect. Keep the approved
backup of the SQL and archive separate. Restarting a listener does not recover previously downloaded files.
