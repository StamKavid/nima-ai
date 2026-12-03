#!/usr/bin/env bash
# Exercise the fictional dossier through a disposable loopback OpenSSH listener.
set -euo pipefail
umask 077

fail() { printf '%s\n' "$1" >&2; exit 1; }
(( EUID != 0 )) || fail 'Run as your regular Ubuntu user with sudo access.'
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
for dependency in sudo ssh ssh-keygen curl ss setsid timeout; do
  command -v "$dependency" >/dev/null || fail "Required command is missing: $dependency"
done
[[ -x /usr/sbin/sshd ]] || fail 'Install Ubuntu openssh-server before running the rehearsal.'
listeners=$(ss -H -ltn '( sport = :2222 or sport = :8765 or sport = :8766 )')
[[ -z "$listeners" ]] || fail 'Ports 2222, 8765 and 8766 must be free.'
sudo -v

client=$(mktemp -d /tmp/nima-dossier-client.XXXXXXXX)
server=
app_pid=
account_created=0
group_created=0
ssh=()
remove_account() {
  local attempt status detail
  for (( attempt=1; attempt<=30; attempt++ )); do
    if detail=$(sudo -n userdel "$account" 2>&1); then
      return 0
    else
      status=$?
    fi
    # userdel returns 8 while an SSH child still uses this test account.
    if (( status != 8 || attempt == 30 )); then break; fi
    if (( attempt == 1 )); then
      printf '%s\n' 'Waiting for the temporary SSH account to become idle (up to 30 seconds).' >&2
    fi
    sleep 1
  done
  printf '%s\n' "$detail" >&2
  return "$status"
}
cleanup() {
  local result=$?
  trap - EXIT INT TERM
  if [[ -S "$client/control" ]]; then
    "${ssh[@]}" -S "$client/control" -O exit "$account@127.0.0.1" >/dev/null 2>&1 || result=1
  fi
  if [[ -n "$server" ]] && sudo -n test -s "$server/pid"; then
    local pid
    pid=$(sudo -n cat "$server/pid") || result=1
    if [[ "$pid" =~ ^[1-9][0-9]+$ ]]; then
      sudo -n kill -TERM "$pid" || result=1
    else
      result=1
    fi
  fi
  if [[ -n "$app_pid" ]] && kill -0 "$app_pid" 2>/dev/null; then
    kill -TERM -- "-$app_pid" 2>/dev/null || result=1
    wait "$app_pid" || [[ $? == 143 ]] || result=1
  fi
  if (( account_created )); then
    if remove_account; then account_created=0; else result=1; fi
  fi
  if (( group_created && ! account_created )); then
    local group_detail group_status=0
    # userdel may already have removed the same-named group.
    group_detail=$(sudo -n groupdel "$account" 2>&1) || group_status=$?
    if (( group_status != 0 && group_status != 6 )); then
      printf '%s\n' "$group_detail" >&2
      result=1
    fi
  fi
  if [[ -n "$server" ]]; then
    if (( result != 0 )); then
      sudo -n cat "$server/sshd.log" > "$client/sshd.log" 2>/dev/null || true
    fi
    sudo -n rm -r -- "$server" || result=1
  fi
  if (( result != 0 )); then
    printf 'Rehearsal failed or cleanup needs attention. Private logs are in %s\n' "$client" >&2
    printf 'Temporary SSH account and directory (if created): %s %s\n' "${account:-}" "$server" >&2
    rm -f -- "$client/pilot" "$client/host"
  else
    rm -r -- "$client"
    printf '%s\n' 'PASS: temporary rehearsal resources cleaned up.'
  fi
  exit "$result"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

server=$(sudo -n mktemp -d /run/nima-dossier-uat.XXXXXXXX)
account="nima_uat_${server##*.}"
account=${account,,}
sudo -n groupadd --system "$account"
group_created=1
sudo -n useradd --system --gid "$account" --no-create-home --shell /usr/sbin/nologin "$account"
account_created=1

ssh-keygen -q -t ed25519 -N '' -f "$client/host"
ssh-keygen -q -t ed25519 -N '' -f "$client/pilot"
printf '[127.0.0.1]:2222 %s\n' "$(cut -d ' ' -f 1,2 "$client/host.pub")" > "$client/known_hosts"
sudo -n chmod 0755 "$server"
if [[ ! -d /run/sshd ]]; then sudo -n install -d -m 0755 /run/sshd; fi
sudo -n install -d -m 0755 "$server/authorized_keys"
sudo -n install -m 0600 "$client/host" "$server/host"
sudo -n install -m 0644 "$client/pilot.pub" "$server/authorized_keys/$account"
sudo -n install -m 0600 /dev/null "$server/sshd.log"
sed -e "s|^HostKey .*|HostKey $server/host|" \
    -e "s|^PidFile .*|PidFile $server/pid|" \
    -e "s|^AuthorizedKeysFile .*|AuthorizedKeysFile $server/authorized_keys/%u|" \
    -e "s|^AllowGroups .*|AllowGroups $account|" \
    infra/dossier/sshd_config > "$client/sshd_config"
sudo -n install -m 0600 "$client/sshd_config" "$server/sshd_config"
effective=$(sudo -n /usr/sbin/sshd -T -f "$server/sshd_config")
for setting in 'strictmodes yes' 'usepam yes' 'permitopen 127.0.0.1:8765' 'maxsessions 0'; do
  grep -Fxq -- "$setting" <<<"$effective" || fail "Unexpected effective SSH configuration: $setting"
done
[[ $(grep '^listenaddress ' <<<"$effective") == 'listenaddress 127.0.0.1:2222' ]] ||
  fail 'Unexpected SSH listener address.'
sudo -n /usr/sbin/sshd -t -f "$server/sshd_config"
sudo -n /usr/sbin/sshd -f "$server/sshd_config" -E "$server/sshd.log"

setsid bash scripts/start-buyer-dossier-uat.sh 8765 > "$client/app.log" 2>&1 &
app_pid=$!
curl_http=(curl --noproxy '*' --silent --show-error --fail --max-time 3)
endpoint=/v1/buyer-dossiers
for (( attempt=0; attempt<60; attempt++ )); do
  kill -0 "$app_pid" 2>/dev/null || fail 'The fictional dossier exited. See app.log.'
  if "${curl_http[@]}" "http://127.0.0.1:8765$endpoint" > "$client/direct.json" 2>/dev/null; then break; fi
  sleep 1
done
[[ -s "$client/direct.json" ]] || fail 'The fictional dossier did not become ready.'

ssh=(ssh -F /dev/null -i "$client/pilot" -p 2222 -o IdentityAgent=none -o IdentitiesOnly=yes
     -o BatchMode=yes -o StrictHostKeyChecking=yes -o "UserKnownHostsFile=$client/known_hosts"
     -o ConnectTimeout=5 -o ExitOnForwardFailure=yes)
timeout 10 "${ssh[@]}" -M -S "$client/control" -fNT -L 127.0.0.1:8766:127.0.0.1:8765 "$account@127.0.0.1"
"${curl_http[@]}" "http://127.0.0.1:8766$endpoint" > "$client/tunnel.json"
"${curl_http[@]}" http://127.0.0.1:8766/ > "$client/tunnel.html"
cmp "$client/direct.json" "$client/tunnel.json"
grep -Fq 'Fictional Works' "$client/tunnel.json"
grep -Fq 'Fictional Services' "$client/tunnel.json"
printf '%s\n' 'Both fictional dossiers served through SSH.'

"${ssh[@]}" -S "$client/control" -O exit "$account@127.0.0.1"
for (( attempt=0; attempt<20; attempt++ )); do
  [[ -z $(ss -H -ltn 'sport = :8766') ]] && break
  sleep .1
done
tunnel_result=0
"${curl_http[@]}" "http://127.0.0.1:8766$endpoint" >/dev/null 2>&1 || tunnel_result=$?
[[ "$tunnel_result" == 7 ]] || fail 'The forwarded port did not close as expected.'
sudo -n rm -- "$server/authorized_keys/$account"
reconnect=0
timeout 10 "${ssh[@]}" -S none -W 127.0.0.1:8765 "$account@127.0.0.1" \
  </dev/null > "$client/reconnect.out" 2> "$client/reconnect.err" || reconnect=$?
[[ "$reconnect" == 255 ]] && grep -Fq 'Permission denied (publickey)' "$client/reconnect.err" ||
  fail 'Revocation was not confirmed. See reconnect.err.'
"${curl_http[@]}" "http://127.0.0.1:8765$endpoint" | cmp - "$client/direct.json"
printf '%s\n' 'PASS: tunnel closed, revoked key refused, fictional dossier still healthy. Source requests: 0.'
