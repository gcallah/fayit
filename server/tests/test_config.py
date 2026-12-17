import server.config as cfg


def test_uses_sqlite():
    env = cfg.apply_settings({})
    assert env['DATABASE'] == 'sqlite'
    assert env['JOURNAL_CODE'] == 'JOPTS'
    assert env['SQLITE_LOC'] == cfg.DATA_DIR


def test_ignores_other_journals_settings():
    env = cfg.apply_settings({'JOURNAL_CODE': 'SFA',
                              'DATABASE': 'MongoDB',
                              'PROJ_DIR': '/elsewhere'})
    assert env['JOURNAL_CODE'] == 'JOPTS'
    assert env['DATABASE'] == 'sqlite'
    assert env['PROJ_DIR'] == cfg.REPO


def test_fayit_prefix_overrides():
    env = cfg.apply_settings({'FAYIT_SQLITE_LOC': '/elsewhere'})
    assert env['SQLITE_LOC'] == '/elsewhere'


def test_secret_key_kept(tmp_path):
    env = {'SQLITE_LOC': str(tmp_path)}
    key = cfg.secret_key(env)
    assert len(key) >= 32
    assert cfg.secret_key(env) == key


def test_secret_key_from_env():
    assert cfg.secret_key({'FAYIT_SECRET_KEY': 'abc'}) == 'abc'
