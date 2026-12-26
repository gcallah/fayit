"""
The public "Submit a paper" form.

Anyone may submit. What makes a submission acceptable, and adding it, is
the journal package's job (manuscripts.core.submit); this module only
renders the form and passes on what was sent.
"""
from flask import Blueprint, render_template, request

import manuscripts.core.query as mqry
import manuscripts.core.submit as msub

AUTHOR_ROWS = 4         # blank author rows on a fresh form
HONEYPOT = 'website'    # hidden field only robots fill in
MAX_UPLOAD_MB = 20

submit = Blueprint('submit', __name__, template_folder='templates')


def authors_from(form) -> list:
    names = form.getlist('author_name')
    emails = form.getlist('author_email')
    return [{'name': n, 'email': e} for n, e in zip(names, emails)]


def render(form=None, error=None, status=200):
    form = form or {}
    authors = list(form.get('authors') or [])
    authors += [{}] * max(AUTHOR_ROWS - len(authors), 0)
    return render_template('submit.html', slug='submit',
                           label='Submit a paper', form=form,
                           authors=authors, error=error,
                           exts=mqry.get_valid_exts(),
                           max_words=msub.MAX_ABSTRACT_WORDS,
                           max_mb=MAX_UPLOAD_MB,
                           honeypot=HONEYPOT), status


@submit.route('/submit', methods=['GET', 'POST'])
def submit_paper():
    if request.method == 'GET':
        return render()
    form = {'title': request.form.get('title', ''),
            'abstract': request.form.get('abstract', ''),
            'text': request.form.get('text', ''),
            'authors': authors_from(request.form)}
    if request.form.get(HONEYPOT):
        # A robot: look as if it worked, add nothing.
        return render_template('submitted.html', slug='submit',
                               label='Thank you', title=form['title'])
    try:
        msub.submit(form['title'], form['abstract'], form['authors'],
                    text=form['text'], file=request.files.get('file'))
    except ValueError as err:
        return render(form, str(err), 400)
    return render_template('submitted.html', slug='submit',
                           label='Thank you', title=' '.join(
                               form['title'].split()))


@submit.app_errorhandler(413)
def too_large(err):
    if request.path != '/submit':
        return err
    return render({}, f'That file is too large: the limit is '
                  f'{MAX_UPLOAD_MB} MB.', 413)
