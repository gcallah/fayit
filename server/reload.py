"""
Restart the PythonAnywhere site, so every worker sees changed data: each
worker process caches the people and manuscripts it has read.
Does nothing elsewhere (locally, restart web.sh yourself).
"""
import os

WSGI = '/var/www/fayit_pythonanywhere_com_wsgi.py'


def reload_site() -> bool:
    """Ask for a restart; True if one was asked for."""
    if os.access(WSGI, os.W_OK):
        os.utime(WSGI)
        return True
    return False
