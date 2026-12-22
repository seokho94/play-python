"""마이그레이션(AC-01)."""

from sqlalchemy import inspect, text

from play.db import make_engine, upgrade_db


def test_빈_DB에_테이블_5개(tmp_path):
    url = f"sqlite:///{(tmp_path / 'new.db').as_posix()}"
    upgrade_db(url)
    upgrade_db(url)  # 다시 실행해도 오류 없음
    engine = make_engine(url)
    tables = set(inspect(engine).get_table_names())
    assert {"users", "chapters", "stages", "progress", "submissions"} <= tables
    with engine.connect() as conn:
        assert conn.execute(text("PRAGMA foreign_keys")).scalar() == 1
        assert conn.execute(text("PRAGMA journal_mode")).scalar() == "wal"
    engine.dispose()


def test_없는_폴더도_만든다(tmp_path):
    url = f"sqlite:///{(tmp_path / 'a' / 'b' / 'play.db').as_posix()}"
    upgrade_db(url)
    assert (tmp_path / "a" / "b" / "play.db").exists()
