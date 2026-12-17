"""
Fayit Insights' settings, applied before BackEndCore or the journal
package is imported (they read the environment at import time).

The journal keeps its data in SQLite: the file sql.db in SQLITE_LOC.
Anything already set in the environment wins, so tests and deployments
can still point elsewhere.
"""
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

JOURNAL_CODE = 'JOPTS'
DATABASE = 'sqlite'
DATA_DIR = os.path.join(REPO, 'data')

DEFAULTS = {
    'JOURNAL_CODE': JOURNAL_CODE,
    # BackEndCore would otherwise default to MongoDB.
    'DATABASE': DATABASE,
    'SQLITE_LOC': DATA_DIR,
    # Uploaded manuscripts go in $PROJ_DIR/journal_submissions.
    'PROJ_DIR': REPO,
}


def apply_defaults(env=os.environ):
    for name, value in DEFAULTS.items():
        env.setdefault(name, value)
    return env
