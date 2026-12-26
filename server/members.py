"""
Logging in, and the pages that show each person their manuscripts.

Accounts are BackEndCore users (email and password). WHICH manuscripts
someone may see, and who may change the journal's settings, are decided
by the journal package (manuscripts.core.access, settings.query); this
module only handles the login session and renders what that allows.
"""
from functools import wraps

from flask import (Blueprint, abort, redirect, render_template, request,
                   session, url_for)

import backendcore.users.login as lgn

import manuscripts.core.access as acc
import manuscripts.core.progress as prg
import manuscripts.core.query as mqry
import manuscripts.core.states as mst
from manuscripts.core.fields import ABSTRACT, AUTHORS, STATE, TEXT, TITLE
import people.admin as padm
import people.query as pqry
import people.roles as rls
import settings.query as sqry
import text.admin as tadm
import text.query as tqry
from text.fields import TEXT as PAGE_TEXT
from server.markup import safe_markdown
from server.reload import reload_site
from people.fields import NAME

SESSION_EMAIL = 'email'

members = Blueprint('members', __name__, template_folder='templates')


def current_email():
    return session.get(SESSION_EMAIL)


def current_person():
    email = current_email()
    return pqry.fetch_by_email(email) if email else None


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_email():
            return redirect(url_for('members.login', next=request.path))
        return view(*args, **kwargs)
    return wrapper


def author_names(manu):
    return ', '.join(a.get(NAME) or '' for a in manu.get(AUTHORS) or [])


def state_name(manu):
    return mst.STATE_MAP.get(manu.get(STATE), manu.get(STATE) or '')


@members.app_context_processor
def member_context():
    person = current_person() if current_email() else None
    return {
        'logged_in': bool(current_email()),
        'can_change_settings': bool(current_email())
        and sqry.may_change(current_email()),
        'can_list_people': bool(current_email())
        and padm.may_list_people(current_email()),
        'can_edit_pages': bool(current_email())
        and tadm.may_edit(current_email()),
        'member_name': (person or {}).get(NAME) or current_email(),
        'author_names': author_names,
        'state_name': state_name,
    }


def safe_next(target):
    """Only follow redirects within this site."""
    if target and target.startswith('/') and not target.startswith('//'):
        return target
    return url_for('members.manuscripts')


@members.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        email = (request.form.get('email') or '').strip().lower()
        password = request.form.get('password') or ''
        if email and password and lgn.login(email, password):
            session.clear()
            session[SESSION_EMAIL] = email
            return redirect(safe_next(request.args.get('next')))
        error = 'That email and password do not match an account.'
    return render_template('login.html', slug='login', label='Log in',
                           error=error), (401 if error else 200)


@members.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return redirect(url_for('site.page'))


@members.route('/manuscripts')
@login_required
def manuscripts():
    limits = sqry.aging_limits()
    return render_template('manuscripts.html', slug='manuscripts',
                           label='Manuscripts', person=current_person(),
                           groups=acc.visible_manuscripts(current_email()),
                           stages=prg.stages(), wide=True,
                           progress=lambda m: prg.progress(m, limits=limits),
                           green_days=limits[0], yellow_days=limits[1])


@members.route('/manuscripts/<manu_id>')
@login_required
def manuscript(manu_id):
    manu = mqry.fetch_by_key(manu_id)
    if not manu:
        abort(404)
    if not acc.may_see(current_email(), manu_id):
        abort(403)
    return render_template('manuscript.html', slug='manuscripts',
                           label=manu.get(TITLE), manu=manu,
                           abstract=manu.get(ABSTRACT),
                           body=safe_markdown(manu.get(TEXT)))


@members.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    """The journal's settings, for those allowed to change them."""
    if not sqry.may_change(current_email()):
        abort(403)
    error = saved = None
    values = sqry.get_all()
    if request.method == 'POST':
        green = request.form.get(sqry.AGING_GREEN_DAYS)
        yellow = request.form.get(sqry.AGING_YELLOW_DAYS)
        try:
            values = sqry.set_aging(green, yellow, current_email())
            saved = 'Saved.'
        except ValueError as err:
            error = str(err)
            values = {sqry.AGING_GREEN_DAYS: green,
                      sqry.AGING_YELLOW_DAYS: yellow}
    return render_template('settings.html', slug='settings',
                           label='Settings', values=values,
                           error=error, saved=saved,
                           green=sqry.AGING_GREEN_DAYS,
                           yellow=sqry.AGING_YELLOW_DAYS), \
        (400 if error else 200)


@members.route('/people')
@login_required
def people_list():
    """Everyone on the journal's records, optionally only one role."""
    if not padm.may_list_people(current_email()):
        abort(403)
    role = request.args.get('role') or None
    try:
        people = padm.directory(role)
    except ValueError:
        abort(404)
    counts = padm.role_counts()
    return render_template('people_list.html', slug='people',
                           label='People', people=people, role=role,
                           role_name=rls.get_descr(role) if role else None,
                           total=len(padm.directory()),
                           choices=[(c, d, counts[c])
                                    for c, d in padm.role_choices()
                                    if counts.get(c)],
                           can_add=padm.may_add_people(current_email()),
                           wide=True)


@members.route('/people/add', methods=['GET', 'POST'])
@login_required
def add_people():
    """Add people to the journal's records, with their roles."""
    if not padm.may_add_people(current_email()):
        abort(403)
    error = done = None
    form = {}
    if request.method == 'POST':
        form = {'name': request.form.get('name', ''),
                'email': request.form.get('email', ''),
                'affiliation': request.form.get('affiliation', ''),
                'roles': request.form.getlist('roles')}
        try:
            result = padm.add_person(form['name'], form['email'],
                                     form['roles'], form['affiliation'])
            done = padm.describe(result)
            form = {}
            reload_site()   # so every worker sees the change
        except ValueError as err:
            error = str(err)
    return render_template('people.html', slug='people', label='Add a person',
                           form=form, error=error, done=done,
                           choices=padm.role_choices()), \
        (400 if error else 200)


@members.route('/edit/', defaults={'slug': ''}, methods=['GET', 'POST'])
@members.route('/edit/<slug>', methods=['GET', 'POST'])
@login_required
def edit_page(slug):
    """Change the text of one of the site's pages."""
    from server.site import PAGES
    if slug not in PAGES:
        abort(404)
    if not tadm.may_edit(current_email()):
        abort(403)
    title, label = PAGES[slug]
    error = None
    if request.method == 'POST':
        body = request.form.get('text', '')
        try:
            tadm.edit(title, body, current_email())
            reload_site()   # so every worker shows the new text
            return redirect(url_for('site.page', slug=slug) if slug
                            else url_for('site.page'))
        except ValueError as err:
            error = str(err)
    else:
        body = (tqry.fetch_by_key(title) or {}).get(PAGE_TEXT, "")
    return render_template('edit_page.html', slug=slug,
                           label=f'Edit {label}', page_label=label,
                           body=body, error=error), (400 if error else 200)
