import server.config as cfg


def test_defaults_to_sqlite():
    env = cfg.apply_defaults({})
    assert env['DATABASE'] == 'sqlite'
    assert env['JOURNAL_CODE'] == 'JOPTS'
    assert env['SQLITE_LOC'] == cfg.DATA_DIR


def test_environment_wins():
    env = cfg.apply_defaults({'SQLITE_LOC': '/elsewhere'})
    assert env['SQLITE_LOC'] == '/elsewhere'
