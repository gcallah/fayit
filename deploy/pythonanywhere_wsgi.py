"""
WSGI entry point for fayit.pythonanywhere.com.

bin/pa_rebuild.sh copies this to /var/www/fayit_pythonanywhere_com_wsgi.py,
which is what PythonAnywhere runs (and replacing it reloads the site).
The web app runs Python 3.13, so the virtualenv must be 3.13 as well.
"""
import os
import site
import sys

HOME = os.path.expanduser('~')
PROJ = os.path.join(HOME, 'fayit')
VENV_SITE = os.path.join(HOME, '.virtualenvs', 'fayit', 'lib',
                         'python3.13', 'site-packages')

# Use the virtualenv's packages without needing the Web tab's setting.
site.addsitedir(VENV_SITE)
for path in (os.path.join(PROJ, 'journal'), PROJ):
    if path not in sys.path:
        sys.path.insert(0, path)

from server.endpoints import app as application  # noqa: E402,F401
