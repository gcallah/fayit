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
    # BackEndCore keeps user accounts in the database this code names
    # (DMM -> userDB); pinned so another project's CLIENT_CODE can't move it.
    'CLIENT_CODE': 'DMM',
}

SECRET_KEY_FILE = 'secret_key'


def apply_settings(env=os.environ):
    for name, value in SETTINGS.items():
        env[name] = env.get(OVERRIDE_PREFIX + name, value)
    return env


def secret_key(env=os.environ):
    """
    The key that signs login cookies: FAYIT_SECRET_KEY if set, else one
    generated once and kept (untracked) beside the database.
    """
    if env.get('FAYIT_SECRET_KEY'):
        return env['FAYIT_SECRET_KEY']
    import secrets
    folder = env.get('SQLITE_LOC', DATA_DIR)
    path = os.path.join(folder, SECRET_KEY_FILE)
    if not os.path.exists(path):
        os.makedirs(folder, exist_ok=True)
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:  # another worker made it first
            pass
        else:
            with os.fdopen(fd, 'w') as f:
                f.write(secrets.token_hex(32))
    with open(path) as f:
        return f.read().strip()
