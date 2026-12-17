#!/usr/bin/env bash
# Deploy main to fayit.pythonanywhere.com over SSH.
# Uses the key ~/.ssh/pythonanywhere_fayit (override with FAYIT_PA_KEY)
# once its public half is in the account's ~/.ssh/authorized_keys.
# Without a key, set the account password in FAYIT_PA_PWD (never commit it).
set -euo pipefail
PA_USER=fayit
PA_HOST=ssh.pythonanywhere.com
KEY="${FAYIT_PA_KEY:-$HOME/.ssh/pythonanywhere_fayit}"
REMOTE='cd ~/fayit && git fetch -q origin && git checkout -q main && git reset -q --hard origin/main && bin/pa_rebuild.sh'
SSH_OPTS=(-o ServerAliveInterval=30)

if [ -n "${FAYIT_PA_PWD:-}" ]; then
    SSHPASS="$FAYIT_PA_PWD" sshpass -e ssh "${SSH_OPTS[@]}" \
        "$PA_USER@$PA_HOST" "$REMOTE" < /dev/null
elif [ -f "$KEY" ]; then
    ssh "${SSH_OPTS[@]}" -i "$KEY" -o IdentitiesOnly=yes \
        -o BatchMode=yes "$PA_USER@$PA_HOST" "$REMOTE" < /dev/null
else
    echo "No deploy key at $KEY and no FAYIT_PA_PWD set." >&2
    exit 1
fi
curl -s -o /dev/null -w "https://fayit.pythonanywhere.com/ -> %{http_code}\n" \
    https://fayit.pythonanywhere.com/
