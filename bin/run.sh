#!/usr/bin/env bash
# Run the Fayit Insights API server locally.
# Settings can be overridden in the environment or in .env.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

set -a
[ -f .env ] && . ./.env
set +a

export PYTHONPATH="$ROOT:$ROOT/journal${PYTHONPATH:+:$PYTHONPATH}"
# JOURNAL_CODE, DATABASE (sqlite), SQLITE_LOC and PROJ_DIR default in
# server/config.py.
export FLASK_ENV=development DEBUG=1
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"

[ -f journal/journal_api/journal.py ] || git submodule update --init
[ -x fayit-venv/bin/flask ] || make dev_env

echo "Starting the Fayit Insights API at http://$HOST:$PORT"
exec fayit-venv/bin/flask --app server.endpoints run --debug \
    --host="$HOST" --port="$PORT"
