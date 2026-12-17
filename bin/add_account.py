#!/usr/bin/env python3
"""
Give someone a login, and their roles on the journal.

    bin/add_account.py email "First Last" --role DE [--role RE ...]
        [--drop-role ED] [--no-login] [--reset]

Asks for the password (twice) without echoing it; --reset changes the
password of an existing login; --no-login only changes roles. A person
may hold several roles (e.g. Deputy Editor and Author): --role adds one,
--drop-role takes one away. Roles are the journal's codes: ED editor,
ME managing editor, DE deputy editor, AU author, RE referee (masthead
roles such as ED also put the person on the public Masthead page).
People already on the journal's records, for
instance as a manuscript's author, keep their record and gain the roles.
"""
import argparse
import getpass
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [REPO, os.path.join(REPO, 'journal')]

import server  # noqa: E402,F401  (Fayit's settings first)
from site_reload import reload_site  # noqa: E402
from backendcore.common.hashing import hash_str_and_salt  # noqa: E402
import backendcore.security.utils as sutils  # noqa: E402
import backendcore.users.query as usr  # noqa: E402
import people.query as pqry  # noqa: E402
import people.roles as rls  # noqa: E402


def ask_password():
    while True:
        pw = getpass.getpass('Password: ')
        if len(pw) < 8:
            print('Use at least 8 characters.')
        elif pw != getpass.getpass('Again: '):
            print("Those didn't match.")
        else:
            return pw


def set_login(email, first, last, password, reset=False):
    if usr.exists(email):
        if not reset:
            print(f'{email} already has a login (use --reset to change '
                  'its password).')
            return
        salt = sutils.gen_salt()
        usr.update_pw(email, salt, hash_str_and_salt(password, salt))
        print(f'Changed the password for {email}.')
    else:
        usr.create_user(email, first, last, password, sutils.gen_salt())
        print(f'Created a login for {email}.')


def set_roles(email, name, roles):
    for role in roles:
        pqry.possibly_new_person_add_role(email, role, name)
    print(f'{name}: {", ".join(rls.get_descr(r) for r in roles)}')


def drop_roles(email, name, roles):
    person = pqry.fetch_by_email(email)
    if not person:
        print(f"{email} is not on the journal's records.")
        return
    for role in roles:
        pqry.remove_role(person, role)
    print(f'{name}: no longer {", ".join(rls.get_descr(r) for r in roles)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('email')
    parser.add_argument('name')
    parser.add_argument('--role', action='append', default=[],
                        choices=rls.VALID_ROLES)
    parser.add_argument('--drop-role', action='append', default=[],
                        choices=rls.VALID_ROLES)
    parser.add_argument('--reset', action='store_true')
    parser.add_argument('--no-login', action='store_true')
    args = parser.parse_args()
    email = args.email.strip().lower()
    first, _, last = args.name.partition(' ')
    if not args.no_login:
        exists = usr.exists(email)
        password = ask_password() if (args.reset or not exists) else None
        set_login(email, first, last, password, args.reset)
    if args.role:
        set_roles(email, args.name, args.role)
    if args.drop_role:
        drop_roles(email, args.name, args.drop_role)
    reload_site()


if __name__ == '__main__':
    main()
