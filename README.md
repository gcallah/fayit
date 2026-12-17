# Fayit Insights

A new journal of theology, philosophy and society.

This repository is the Fayit Insights journal site. Everything that is not
specific to Fayit Insights (manuscript workflow, people and roles, editable
page text) comes from the shared
[journal](https://github.com/gcallah/journal) package. That package sits here
as the git submodule `journal/`, and its Flask-RESTX API is mounted, along
with BackEndCore's user, text and security namespaces, by
`server/endpoints.py`.

## Getting started

```sh
git clone --recurse-submodules git@github.com:gcallah/fayit.git
cd fayit
make dev_env      # makes fayit-venv (Python 3.13, as on PythonAnywhere) and installs everything
./web.sh          # web pages at http://127.0.0.1:8080
./local.sh        # the API, Swagger UI at http://127.0.0.1:8000
```

If you cloned without `--recurse-submodules`, `make submodule` fetches the
journal package.

## The web site

There are three Flask apps (`server/apps.py`): the API alone, with its
Swagger UI at `/` (`local.sh`); the web pages alone (`web.sh`); and both
together, pages at `/` and Swagger UI at `/api/`, for hosting on one domain
(`server/endpoints.py`, used on PythonAnywhere). Both scripts take `PORT=`.

For now the public pages are rendered by Flask itself (`server/site.py`,
`server/templates/`, `server/static/style.css`). A React front end may
replace them later; it would use the same API.

- Page text is Markdown in the journal's text store. It is seeded from
  `content/pages/<title>.md` by `make seed` (see `content/README.md`).
  Restart a running server afterwards, because texts are cached.
- The pages and their order are set by `PAGES` in `server/site.py`.
- The masthead page lists the people who hold masthead roles.
- **Log in** (`server/members.py`): people with a login see manuscripts by
  role. An Editor sees every submission; anyone else sees the ones they
  wrote (matched by email) and the ones they referee. Give someone a login
  and roles with `bin/add_account.py email "First Last" --role ED` (it asks
  for the password; on PythonAnywhere run it over `ssh -t`). Login cookies
  are signed with a key kept in `data/secret_key`.
- `bin/add_manuscript.py paper.md --author "Name <email>"` adds a
  manuscript from Markdown; `bin/link_author.py "Name" email` attaches an
  email to an author added without one (emails stay out of this public
  repo).
- Every colour, font and width is in `:root` at the top of `style.css`.

## Settings

The journal's data lives in SQLite, in the single file `data/sql.db`, so
there is no database server to run. The defaults are set in
`server/config.py` before anything else loads. They replace any
`JOURNAL_CODE`, `DATABASE`, etc. left in your shell by another project
(otherwise you would see that journal's data). To override one on
purpose, set it with a `FAYIT_` prefix (e.g. `FAYIT_SQLITE_LOC`), in the
environment or in `.env`:

| Variable       | Default        | Meaning                                             |
|----------------|----------------|-----------------------------------------------------|
| `JOURNAL_CODE` | `JOPTS`        | Prefix for this journal's tables (`JOPTS_manuscripts`...) |
| `SQLITE_LOC`   | `data/`        | Folder holding `sql.db`                             |
| `PROJ_DIR`     | repo root      | Uploads go in `$PROJ_DIR/journal_submissions`       |
| `PORT`         | 8000 / 8080    | Dev server port (`local.sh` / `web.sh`)             |

The journal package must be on `PYTHONPATH` as `journal/` itself, not just
the repo root, because it imports its modules by top-level name. That means
this repo must never have its own top-level `text`, `people` or
`manuscripts` packages, because they would shadow the package's.

## Deploying

The site is hosted at https://fayit.pythonanywhere.com (Python 3.13).
`make deploy` connects over SSH and runs `bin/pa_rebuild.sh` there. That
script resets `~/fayit` to `origin/main`, installs the requirements into
`~/.virtualenvs/fayit`, loads `content/pages/`, and installs
`deploy/pythonanywhere_wsgi.py` as the site's WSGI file, which reloads it.
It logs in with the key `~/.ssh/pythonanywhere_fayit`, whose public half
must be in `~/.ssh/authorized_keys` on the account. Failing that, set the
account password in `FAYIT_PA_PWD` for the run; never commit it.

## Tests

- `make all_tests` lints and tests this repo, checking that the app boots
  with the journal API mounted.
- `make journal_tests` runs the journal package's own suite.
- `make jupdate` moves the submodule to the package's latest `main` and
  re-tests. Commit the new submodule pointer if everything passes.
