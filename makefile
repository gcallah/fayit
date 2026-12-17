include common.mk

VENV_PYTHON ?= python3.13

.PHONY: dev_env submodule api web seed deploy all_tests journal_tests jupdate github

# Python 3.13, to match the PythonAnywhere web app.
dev_env: submodule
	[ -x $(VENV)/bin/python ] || $(VENV_PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install --upgrade pip
	$(VENV)/bin/pip install -r requirements-dev.txt

submodule:
	git submodule update --init

# The API with Swagger UI on :8000, and the web pages on :8080.
api:
	./local.sh

web:
	./web.sh

# Load content/pages/*.md into the text store, and add the demo
# manuscripts in content/manuscripts/ (restart a running server).
seed:
	$(PYTHON) bin/seed_texts.py
	$(PYTHON) bin/seed_manuscripts.py

# Fayit's own tests (the app boots with the journal API mounted).
all_tests:
	cd server; $(MAKE) tests

# The journal package's own suite, run as Fayit.
journal_tests:
	cd journal; PATH=$(FAYIT_ROOT)/$(VENV)/bin:$$PATH $(MAKE) all_tests PYTHONPATH=$(FAYIT_ROOT)/journal

# Move the journal submodule to the package's latest main, then test.
jupdate:
	cd journal; git fetch origin; git checkout origin/main
	$(MAKE) all_tests

github:
	-git commit -a
	git push origin HEAD:main

# Deploy main to fayit.pythonanywhere.com (see bin/deploy.sh).
deploy:
	bin/deploy.sh
