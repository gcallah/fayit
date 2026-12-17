#!/usr/bin/env bash
# Deploy main to fayit.pythonanywhere.com over SSH.
# Needs the PythonAnywhere password in FAYIT_PA_PWD (never in this repo),
# or an SSH key installed on the account (then FAYIT_PA_PWD can be unset).
set -euo pipefail
PA_USER=fayit
PA_HOST=ssh.pythonanywhere.com
REMOTE='cd ~/fayit && git fetch -q origin && git checkout -q main && git reset -q --hard origin/main && bin/pa_rebuild.sh'

if [ -n "${FAYIT_PA_PWD:-}" ]; then
    SSHPASS="$FAYIT_PA_PWD" sshpass -e ssh -o ServerAliveInterval=30 \
        "$PA_USER@$PA_HOST" "$REMOTE" < /dev/null
else
    ssh -o ServerAliveInterval=30 "$PA_USER@$PA_HOST" "$REMOTE" < /dev/null
fi
curl -s -o /dev/null -w "https://fayit.pythonanywhere.com/ -> %{http_code}\n" \
    https://fayit.pythonanywhere.com/
