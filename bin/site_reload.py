"""
Restart the PythonAnywhere site, so it sees data changed by a script.
(The work is done by server.reload.)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server.reload import reload_site as _reload  # noqa: E402


def reload_site():
    if _reload():
        print('Restarted the site (give it half a minute).')
