#!/usr/bin/env bash
# Runs ON PythonAnywhere (bin/deploy.sh calls it): fetch main, install
# requirements, load the page texts, and reload the site.
set -euo pipefail
PROJ="$HOME/fayit"
VENV="$HOME/.virtualenvs/fayit"
PYTHON=python3.13        # must match the web app's Python version
WSGI=/var/www/fayit_pythonanywhere_com_wsgi.py
BRANCH="${BRANCH:-main}"

cd "$PROJ"
echo "Updating to origin/$BRANCH"
git fetch -q origin
git checkout -q "$BRANCH"
git reset -q --hard "origin/$BRANCH"
git submodule update --init -q

[ -x "$VENV/bin/python" ] || "$PYTHON" -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q -r requirements.txt
# Uploaded papers (docx etc.) are converted with pandoc, which
# PythonAnywhere doesn't have: fetch it once into ~/bin.
"$VENV/bin/python" -c "import pypandoc; pypandoc.ensure_pandoc_installed(quiet=True)"

echo "Loading page texts and demo manuscripts"
PYTHONPATH="$PROJ:$PROJ/journal" "$VENV/bin/python" bin/seed_texts.py
PYTHONPATH="$PROJ:$PROJ/journal" "$VENV/bin/python" bin/seed_manuscripts.py

echo "Reloading the site"
cp deploy/pythonanywhere_wsgi.py "$WSGI"
echo "Done."
