"""
Logging in, and the pages that show each person their manuscripts.

Accounts are BackEndCore users (email and password). WHICH manuscripts
someone may see, and who may change the journal's settings, are decided
by the journal package (manuscripts.core.access, settings.query); this
module only handles the login session and renders what that allows.
"""
from functools import wraps
from urllib.parse import quote, urlencode

from flask import (Blueprint, abort, flash, make_response, redirect,
                   render_template, request, session, url_for)

import backendcore.users.login as lgn

import manuscripts.core.access as acc
import manuscripts.core.progress as prg
import manuscripts.core.workflow as wf
import manuscripts.core.query as mqry
import manuscripts.core.states as mst
from manuscripts.core.fields import ABSTRACT, AUTHORS, STATE, TEXT, TITLE
import people.accounts as acct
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
        'can_issue_passwords': bool(current_email())
        and acct.may_issue(current_email()),
        'has_login': acct.has_login,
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
            if acct.must_change(email):
                return redirect(url_for('members.account'))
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
                           can_act=lambda manu_id: bool(
                               wf.actions_for(current_email(), manu_id)),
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


@members.route('/account', methods=['GET', 'POST'])
@login_required
def account():
    """Your own details, and changing your password."""
    email = current_email()
    error = done = None
    if request.method == 'POST':
        try:
            acct.change_password(email, request.form.get('current'),
                                 request.form.get('new'),
                                 request.form.get('again'))
            done = 'Your password has been changed.'
        except ValueError as err:
            error = str(err)
    person = current_person() or {}
    return render_template('account.html', slug='account', label='Account',
                           email=email, name=person.get(NAME),
                           roles=[rls.get_descr(r) or r
                                  for r in person.get(rls.ROLES) or []],
                           must_change=acct.must_change(email),
                           min_length=acct.MIN_LENGTH,
                           error=error, done=done), (400 if error else 200)


@members.route('/people/password', methods=['POST'])
@login_required
def issue_password():
    """Make someone a temporary password and show it, once, to the editor."""
    if not acct.may_issue(current_email()):
        abort(403)
    email = (request.form.get('email') or '').strip().lower()
    person = pqry.fetch_by_email(email)
    if not person:
        abort(404)
    had_login = acct.has_login(email)
    password = acct.issue(email)
    login_url = url_for('members.login', _external=True)
    name = person.get(NAME) or email
    resp = make_response(render_template(
        'password_issued.html', slug='people', label='New password',
        name=name, email=email, password=password, had_login=had_login,
        login_url=login_url, mail_link=mail_link(name, email, password,
                                                 login_url)))
    resp.headers['Cache-Control'] = 'no-store'
    return resp


def mail_link(name, email, password, login_url) -> str:
    """A mailto: link with a ready-made message giving the password."""
    first = name.split()[0] if name else ''
    body = (f'Dear {first},\n\n'
            f'You now have a login for the Fayit Insights website.\n\n'
            f'  Log in at: {login_url}\n'
            f'  Email: {email}\n'
            f'  Temporary password: {password}\n\n'
            'When you first log in, you will be asked to choose your own '
            'password on your Account page.\n')
    return 'mailto:' + quote(email) + '?' + urlencode(
        {'subject': 'Your Fayit Insights login', 'body': body},
        quote_via=quote)


@members.route('/manuscripts/<manu_id>/actions', methods=['GET', 'POST'])
@login_required
def manuscript_actions(manu_id):
    """What the person logged in may do to this paper now, and doing it."""
    email = current_email()
    manu = mqry.fetch_by_key(manu_id)
    if not manu:
        abort(404)
    if not acc.may_see(email, manu_id):
        abort(403)
    error = None
    if request.method == 'POST':
        form = request.form
        try:
            new_state = wf.perform(
                email, manu_id, form.get('action'), form.get('shown_state'),
                referee=form.get('referee') or None,
                state=form.get('state') or None,
                verdict=form.get('verdict') or None,
                report=form.get('report'))
            flash(f'“{manu.get(TITLE)}”: '
                  f'{mst.STATE_MAP.get(new_state, new_state)}.')
            return redirect(url_for('members.manuscripts'))
        except ValueError as err:
            error = str(err)
    manu = mqry.fetch_by_key(manu_id)     # fresh, after any refresh
    editor = acc.may_see_all(email)
    actions = wf.actions_for(email, manu_id)
    needs = {a['needs'] for a in actions}
    progress = prg.progress(manu)
    return render_template(
        'manuscript_actions.html', slug='manuscripts',
        label=f'Move: {manu.get(TITLE)}', manu=manu, manu_id=manu_id,
        state=manu.get(STATE), state_label=state_name(manu),
        days=progress['days'], aging=progress['aging'], actions=actions,
        stage_names=mst.STATE_MAP,
        candidates=(wf.referee_candidates(manu_id)
                    if wf.NEW_REFEREE in needs else []),
        referees=wf.referees(manu_id) if editor else [],
        state_choices=wf.state_choices(manu.get(STATE)),
        verdicts=list(wf.VERDICT_LABELS.items()),
        history=wf.history(manu_id) if editor else [],
        error=error), (400 if error else 200)
