"""
Fayit Insights' settings, applied before BackEndCore or the journal
package is imported (they read the environment at import time).

The journal keeps its data in SQLite: the file sql.db in data/. These
settings deliberately REPLACE whatever the shell has set, because a
terminal used for another journal (JOURNAL_CODE=SFA, DATABASE=MongoDB...)
would otherwise show that journal's data. To override one on purpose,
set it with a FAYIT_ prefix, e.g. FAYIT_SQLITE_LOC=/some/folder.
"""
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

JOURNAL_CODE = 'JOPTS'
DATABASE = 'sqlite'
DATA_DIR = os.path.join(REPO, 'data')
OVERRIDE_PREFIX = 'FAYIT_'

SETTINGS = {
    'JOURNAL_CODE': JOURNAL_CODE,
    # BackEndCore would otherwise default to MongoDB.
    'DATABASE': DATABASE,
    'SQLITE_LOC': DATA_DIR,
    # Uploaded manuscripts go in $PROJ_DIR/journal_submissions.
    'PROJ_DIR': REPO,
}


def apply_settings(env=os.environ):
    for name, value in SETTINGS.items():
        env[name] = env.get(OVERRIDE_PREFIX + name, value)
    return env
