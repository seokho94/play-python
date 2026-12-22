"""스테이지 동기화(AC-02, AC-03)."""

import pytest
from sqlalchemy import select

from play.content.loader import ContentError
from play.content.sync import sync_content
from play.models import Chapter, Stage


def _stages(session) -> dict[str, Stage]:
    session.expire_all()
    return {s.id: s for s in session.scalars(select(Stage))}


def test_처음_동기화(db_session):
    stages = _stages(db_session)
    assert sorted(stages) == ["ch01-s01", "ch01-s02", "ch02-s01", "ch02-s02"]
    assert all(s.active for s in stages.values())
    assert [s.position for s in sorted(stages.values(), key=lambda s: s.id)] == [0, 1, 0, 1]
    assert len({s.version for s in stages.values()}) == 4


def test_다시_동기화하면_그대로(db_session, m2_settings):
    report = sync_content(db_session, m2_settings.content_dir)
    assert report.added == report.updated == report.deactivated == []


def test_파일을_고치면_그_행만_버전이_바뀐다(db_session, m2_settings):
    before = {k: v.version for k, v in _stages(db_session).items()}
    path = m2_settings.content_dir / "chapters" / "ch01" / "s01.yaml"
    path.write_text(
        path.read_text(encoding="utf-8").replace("title: 출력", "title: 새 제목"), "utf-8"
    )
    report = sync_content(db_session, m2_settings.content_dir)
    after = {k: v.version for k, v in _stages(db_session).items()}
    assert report.updated == ["ch01-s01"]
    assert after["ch01-s01"] != before["ch01-s01"]
    assert after["ch01-s02"] == before["ch01-s02"]


def test_파일을_지우면_비활성_다시_만들면_활성(db_session, m2_settings):
    path = m2_settings.content_dir / "chapters" / "ch01" / "s02.yaml"
    text = path.read_text(encoding="utf-8")
    path.unlink()
    report = sync_content(db_session, m2_settings.content_dir)
    assert report.deactivated == ["ch01-s02"]
    assert _stages(db_session)["ch01-s02"].active is False
    path.write_text(text, encoding="utf-8")
    sync_content(db_session, m2_settings.content_dir)
    assert _stages(db_session)["ch01-s02"].active is True


def test_챕터를_지우면_챕터와_스테이지_비활성(db_session, m2_settings):
    import shutil

    shutil.rmtree(m2_settings.content_dir / "chapters" / "ch02")
    sync_content(db_session, m2_settings.content_dir)
    db_session.expire_all()
    assert db_session.get(Chapter, "ch02").active is False
    assert _stages(db_session)["ch02-s01"].active is False


def test_스키마_오류면_DB를_바꾸지_않는다(db_session, m2_settings):  # AC-03
    before = {k: (v.version, v.active) for k, v in _stages(db_session).items()}
    good = m2_settings.content_dir / "chapters" / "ch01" / "s01.yaml"
    good.write_text(good.read_text(encoding="utf-8").replace("title: 출력", "title: 바뀜"), "utf-8")
    bad = m2_settings.content_dir / "chapters" / "ch01" / "s02.yaml"
    bad.write_text("type: quiz\n", encoding="utf-8")
    with pytest.raises(ContentError):
        sync_content(db_session, m2_settings.content_dir)
    db_session.rollback()
    after = {k: (v.version, v.active) for k, v in _stages(db_session).items()}
    assert after == before


def test_errors_yaml_오류면_동기화_실패(db_session, m2_settings):  # AC-04
    (m2_settings.content_dir / "errors.yaml").write_text(
        "_default:\n  title: a\n  explain: b\n  hint: c\n", encoding="utf-8"
    )
    with pytest.raises(ContentError, match="필수 해설이 없다"):
        sync_content(db_session, m2_settings.content_dir)
