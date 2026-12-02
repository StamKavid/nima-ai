#!/usr/bin/env bash
# Check the effective OpenSSH policy for one intended pilot connection.
set -euo pipefail

if (( $# != 4 )); then
  printf 'Usage: %s CONFIG ACCOUNT CLIENT_IPV4 LISTENER_IPV4\n' "$0" >&2
  exit 2
fi
config=$1
account=$2
client_address=$3
listener_address=$4
if [[ ! "$account" =~ ^[a-z_][a-z0-9_-]*$ ||
      ! "$client_address" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ||
      ! "$listener_address" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ||
      "$listener_address" == 0.0.0.0 ]]; then
  printf '%s\n' 'Provide a pilot account and explicit IPv4 addresses.' >&2
  exit 2
fi

/usr/sbin/sshd -t -f "$config"
effective=$(/usr/sbin/sshd -T -f "$config" \
  -C "user=$account,host=$client_address,addr=$client_address,laddr=$listener_address,lport=2222")

failed=0
while IFS= read -r expected; do
  if ! grep -Fxq -- "$expected" <<<"$effective"; then
    printf 'Effective SSH policy must contain: %s\n' "$expected" >&2
    failed=1
  fi
done <<EOF_POLICY
port 2222
addressfamily inet
listenaddress $listener_address:2222
strictmodes yes
usepam yes
allowgroups nima-pilot
authorizedkeysfile /etc/nima-dossier/authorized_keys/%u
authorizedkeyscommand none
trustedusercakeys none
permitrootlogin no
pubkeyauthentication yes
authenticationmethods publickey
passwordauthentication no
kbdinteractiveauthentication no
permitemptypasswords no
maxsessions 0
permittty no
permituserrc no
permituserenvironment no
allowagentforwarding no
x11forwarding no
permittunnel no
allowstreamlocalforwarding no
allowtcpforwarding local
permitopen 127.0.0.1:8765
permitlisten none
gatewayports no
EOF_POLICY

# OpenSSH permits multiple listen addresses. The pilot has exactly one.
if [[ $(grep -c '^listenaddress ' <<<"$effective") != 1 ]]; then
  printf '%s\n' 'The pilot SSH listener must have exactly one bind address.' >&2
  failed=1
fi
# Forwarding allow lists can also have multiple entries in effective output.
if [[ $(grep -c '^permitopen ' <<<"$effective") != 1 ]]; then
  printf '%s\n' 'The pilot SSH profile must have exactly one allowed destination.' >&2
  failed=1
fi
if (( failed != 0 )); then exit 1; fi
printf '%s\n' 'Dossier SSH profile passed. Verify actual sign-in and revocation on this host.'
