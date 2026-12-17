"""
Restart the PythonAnywhere site, so it sees data changed by a script:
the web app caches the people and manuscripts it has read.
Does nothing elsewhere (restart web.sh yourself).
"""
import os

WSGI = '/var/www/fayit_pythonanywhere_com_wsgi.py'


def reload_site():
    if os.access(WSGI, os.W_OK):
        os.utime(WSGI)
        print('Restarted the site (give it half a minute).')
