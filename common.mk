# Common make variables and targets.
FAYIT_ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))

# The journal package imports its modules by top-level name, so its
# directory goes on the path as well as ours.
export PYTHONPATH := $(FAYIT_ROOT):$(FAYIT_ROOT)/journal$(if $(PYTHONPATH),:$(PYTHONPATH))

# The journal code (JOPTS) and SQLite storage (data/sql.db) are set in
# server/config.py; tests use data/test_sql.db.

# The virtualenv (named like act.sh expects).
VENV ?= fayit-venv
PYTHON ?= $(FAYIT_ROOT)/$(VENV)/bin/python
PYLINT = $(PYTHON) -m flake8
PYLINTFLAGS = --exclude=__main__.py
PYTHONFILES = $(wildcard *.py)
PYTESTFLAGS = -vv --cov-branch --cov-report term-missing --tb=short -W ignore::FutureWarning

FORCE:

tests: lint pytests

lint: $(patsubst %.py,%.pylint,$(PYTHONFILES))

%.pylint:
	$(PYLINT) $(PYLINTFLAGS) $*.py

pytests: FORCE
	export TEST_DB=1; $(PYTHON) -m pytest $(PYTESTFLAGS) --cov=$(PKG)
