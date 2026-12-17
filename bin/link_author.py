#!/usr/bin/env python3
"""
Attach an email to an author who was added without one.

    bin/link_author.py "Joel Duwai" jduwai@gmail.com

Sets the email on that person's record in the people store (only if
their record has no email yet) and on every manuscript that lists them
as an author without an email, so they can then be given a login with
bin/add_account.py and see their papers. Emails stay in the database,
not in this (public) repository.
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [REPO, os.path.join(REPO, 'journal')]

import server  # noqa: E402,F401  (Fayit's settings first)
from site_reload import reload_site  # noqa: E402
from backendcore.common.constants import EMAIL  # noqa: E402
import manuscripts.core.query as mqry  # noqa: E402
from manuscripts.core.fields import AUTHORS, TITLE  # noqa: E402
import people.query as pqry  # noqa: E402
from people.fields import NAME  # noqa: E402


def link(name, email):
    email = email.strip().lower()
    if pqry.fetch_by_email(email):
        print(f'Someone already has {email}; nothing changed.')
        return False
    people = [(pid, p) for pid, p in pqry.fetch_dict().items()
              if p.get(NAME) == name and not p.get(EMAIL)]
    if len(people) != 1:
        print(f'Expected one emailless record for {name}, '
              f'found {len(people)}; nothing changed.')
        return False
    pid, person = people[0]
    person[EMAIL] = email
    pqry.update(pid, person)
    print(f'{name}: email set.')
    for manu_id, manu in mqry.fetch_dict().items():
        authors = manu.get(AUTHORS) or []
        changed = False
        for author in authors:
            if author.get(NAME) == name and not author.get(EMAIL):
                author[EMAIL] = email
                changed = True
        if changed:
            mqry.update_fld(manu_id, AUTHORS, authors)
            print(f'  author of: {manu.get(TITLE)}')
    return True


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    if link(sys.argv[1], sys.argv[2]):
        reload_site()
