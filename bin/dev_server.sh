#!/usr/bin/env bash
# Shared by local.sh and web.sh: start one of the Flask apps for
# development. Usage: bin/dev_server.sh <module> <default port> <what>.
# Settings can be overridden in the environment or in .env.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
MODULE="$1"
DEFAULT_PORT="$2"
WHAT="$3"

set -a
[ -f .env ] && . ./.env
set +a

# JOURNAL_CODE, DATABASE (sqlite), SQLITE_LOC and PROJ_DIR are set by
# server/config.py, whatever the shell has (FAYIT_<name> overrides).
export PYTHONPATH="$ROOT:$ROOT/journal${PYTHONPATH:+:$PYTHONPATH}"
export FLASK_ENV=development DEBUG=1
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-$DEFAULT_PORT}"

[ -f journal/journal_api/journal.py ] || git submodule update --init
[ -x fayit-venv/bin/flask ] || make dev_env

echo "Starting the Fayit Insights $WHAT at http://$HOST:$PORT"
exec fayit-venv/bin/flask --app "$MODULE" run --debug \
    --host="$HOST" --port="$PORT"
