"""M21 수업 화면과 끼워 넣은 스테이지: 형식 규칙, 콘텐츠 검사, 수업 API, 기존 진행 보존."""

from dataclasses import replace
from pathlib import Path

import pytest
import yaml
from conftest import write_test_content
from fastapi.testclient import TestClient
from test_stage_types import PREDICT

from play.content.check import check_content
from play.content.loader import ContentError, load_chapter_file, load_content
from play.content.schema import Chapter
from play.content.sync import content_version

LESSON = """\
lesson:
  - title: 출력
    body: "`print()`는 값을 보여준다."
    example: print("안녕")
  - title: 주석
    body: "`#` 뒤는 실행되지 않는다."
    example: |
      # 주석
      print(1)
  - title: 설명만
    body: 예제가 없는 주제도 된다.
"""


def add_lesson(content: Path, chapter: str = "ch01", lesson: str = LESSON) -> None:
    head = content / "chapters" / chapter / "chapter.yaml"
    head.write_text(head.read_text(encoding="utf-8") + lesson, encoding="utf-8")


def write_chapter(tmp_path: Path, extra: str) -> Path:
    path = tmp_path / "chapter.yaml"
    path.write_text("title: 시험\nintro: 소개\n" + extra, encoding="utf-8")
    return path


# ---- 형식 규칙(AC-03) ----


def test_수업을_읽는다(tmp_path):
    chapter = load_chapter_file(write_chapter(tmp_path, LESSON))
    assert isinstance(chapter, Chapter)
    assert [s.title for s in chapter.lesson] == ["출력", "주석", "설명만"]
    assert chapter.lesson[2].example is None


@pytest.mark.parametrize(
    ("lesson", "message"),
    [
        ("lesson:\n  - {title: a, body: b}\n  - {title: c, body: d}\n", "lesson: 항목이 부족하다"),
        ("lesson:\n" + "  - {title: a, body: b}\n" * 6, "lesson: 항목이 너무 많다"),
        ("lesson:\n" + "  - {title: ' ', body: b}\n" * 3, "비어 있으면 안 된다"),
        ("lesson:\n" + "  - {title: a, body: ''}\n" * 3, "비어 있으면 안 된다"),
        (
            yaml.dump({"lesson": [{"title": "a", "body": "b", "example": "x = 1\n" * 16}] * 3}),
            "15줄 이하",
        ),
    ],
)
def test_수업_형식_규칙(tmp_path, lesson, message):
    path = write_chapter(tmp_path, lesson)
    with pytest.raises(ContentError) as info:
        load_chapter_file(path)
    text = "\n".join(info.value.messages)
    assert message in text and str(path) in text


def test_던전_층에는_수업을_쓰지_않는다(tmp_path):
    from play.content.schema import Floor

    path = tmp_path / "floor.yaml"
    path.write_text(
        "title: 층\nintro: 소개\nrecommended_chapter: 1\nboss: r01\n" + LESSON, encoding="utf-8"
    )
    with pytest.raises(ContentError, match="정의되지 않은 필드"):
        load_chapter_file(path, Floor)


def test_수업이_없는_챕터의_버전은_그대로다():
    # M21 전 저장본과 같은 해시여야 모든 챕터가 "바뀜"으로 다시 쓰이지 않는다
    chapter = Chapter(title="t", intro="i")
    assert chapter.model_dump(mode="json", exclude_none=True) == {"title": "t", "intro": "i"}
    assert content_version(chapter.model_dump(mode="json", exclude_none=True)) == content_version(
        {"title": "t", "intro": "i"}
    )


def test_끼워_넣은_스테이지는_바로_앞_스테이지_뒤에_온다(tmp_path):
    content = write_test_content(tmp_path / "content")
    (content / "chapters" / "ch01" / "s01a.yaml").write_text(PREDICT, encoding="utf-8")
    chapters = load_content(content)
    assert [s.id for s in chapters[0].stages] == ["ch01-s01", "ch01-s01a", "ch01-s02"]


# ---- 콘텐츠 검사(AC-02) ----


def test_수업_예제를_실행해_검사한다(tmp_path, executor, settings):
    content = write_test_content(tmp_path / "content")
    add_lesson(content)
    bad = LESSON.replace('example: print("안녕")', "example: print(input())")
    add_lesson(content, "ch02", bad)
    report = check_content(content, executor, settings)
    lessons = {lesson.stage_id: lesson.problems for lesson in report.lessons}
    assert lessons["ch01 수업"] == []
    assert lessons["ch02 수업"] == [
        "수업 1번 예제가 정상으로 끝나지 않는다(EOFError: EOF when reading a line)"
    ]
    assert not report.ok


# ---- API(AC-04) ----


@pytest.fixture
def lesson_client(settings, tmp_path):
    from play.api.app import create_app
    from play.content.sync import sync_content
    from play.db import make_engine, make_session_factory, upgrade_db

    # client 고정 장치와 같은 시험에서 쓰므로 폴더·DB 이름을 따로 둔다
    content = write_test_content(tmp_path / "lesson-content")
    add_lesson(content)
    add_lesson(content, "ch02")
    db_url = f"sqlite:///{(tmp_path / 'lesson.db').as_posix()}"
    lesson_settings = replace(settings, content_dir=content, database_url=db_url)
    upgrade_db(db_url)
    engine = make_engine(db_url)
    session = make_session_factory(engine)()
    sync_content(session, content)
    session.close()
    engine.dispose()
    app = create_app(lesson_settings)
    with TestClient(app) as client:
        yield client
    app.state.play.engine.dispose()


def test_챕터_상세에_수업_주제_수(lesson_client, client):
    assert lesson_client.get("/api/chapters/ch01").json()["lesson_topics"] == 3
    # 수업이 없는 챕터는 0(기본 시험 콘텐츠)
    assert client.get("/api/chapters/ch01").json()["lesson_topics"] == 0


def test_수업_응답과_첫_스테이지(lesson_client):
    data = lesson_client.get("/api/chapters/ch01/lesson").json()
    assert data["chapter_position"] == 1 and data["chapter_title"] == "ch01 제목"
    assert [s["title"] for s in data["sections"]] == ["출력", "주석", "설명만"]
    assert data["sections"][2]["example"] is None
    assert data["first_stage_id"] == "ch01-s01"
    lesson_client.post("/api/stages/ch01-s01/submissions", json={"code": "print(1)"})
    assert lesson_client.get("/api/chapters/ch01/lesson").json()["first_stage_id"] == "ch01-s02"


def test_잠긴_챕터와_수업_없는_챕터(lesson_client, client):
    assert lesson_client.get("/api/chapters/ch02/lesson").status_code == 403
    assert (
        lesson_client.post("/api/chapters/ch02/lesson/runs", json={"code": "1"}).status_code == 403
    )
    assert client.get("/api/chapters/ch01/lesson").status_code == 404
    assert lesson_client.get("/api/chapters/ch99/lesson").status_code == 404


def test_수업_예제_실행은_기록을_남기지_않는다(lesson_client):
    run = lesson_client.post("/api/chapters/ch01/lesson/runs", json={"code": "print('바꿔 봄')"})
    assert run.status_code == 200 and run.json()["stdout"] == "바꿔 봄\n"
    error = lesson_client.post("/api/chapters/ch01/lesson/runs", json={"code": "print(x)"}).json()
    assert error["status"] == "error" and error["error_guide"]["key"] == "NameError"
    too_big = lesson_client.post("/api/chapters/ch01/lesson/runs", json={"code": "#" * 20000})
    assert too_big.status_code == 413
    summary = lesson_client.get("/api/chapters/ch01").json()["stages"]
    assert all(s["state"] != "cleared" for s in summary)
    assert lesson_client.get("/api/stages/ch01-s01/submissions").json()["submissions"] == []
    assert lesson_client.get("/api/stages/ch01-s01").json()["draft_code"] is None


# ---- 기존 진행 보존(AC-05) ----


def test_끼워_넣어도_기존_진행이_유지된다(settings, tmp_path):
    from play.api.app import create_app
    from play.content.sync import sync_content
    from play.db import make_engine, make_session_factory, upgrade_db

    content = write_test_content(tmp_path / "content")
    db_url = f"sqlite:///{(tmp_path / 'play.db').as_posix()}"
    app_settings = replace(settings, content_dir=content, database_url=db_url)
    upgrade_db(db_url)

    def sync() -> None:
        engine = make_engine(db_url)
        session = make_session_factory(engine)()
        sync_content(session, content)
        session.close()
        engine.dispose()

    sync()
    app = create_app(app_settings)
    with TestClient(app) as client:
        double = (
            "def double(n):\n    return n * 2\n"
            "secret = 'SECRET_VALUE_42'\nprint('HIDDEN_OUTPUT_77')\n"
        )
        assert client.post("/api/stages/ch01-s01/submissions", json={"code": "print(1)"}).json()[
            "passed"
        ]
        assert client.post("/api/stages/ch01-s02/submissions", json={"code": double}).json()[
            "passed"
        ]
        cookies = dict(client.cookies)
    app.state.play.engine.dispose()

    # 끼워 넣기: ch01-s01 뒤에 예측 스테이지
    (content / "chapters" / "ch01" / "s01a.yaml").write_text(PREDICT, encoding="utf-8")
    sync()
    app = create_app(app_settings)
    with TestClient(app, cookies=cookies) as client:
        stages = client.get("/api/chapters/ch01").json()["stages"]
        assert [(s["id"], s["state"], s["best_stars"]) for s in stages] == [
            ("ch01-s01", "cleared", 3),
            ("ch01-s01a", "open", 0),
            ("ch01-s02", "cleared", 3),
        ]
        # 다음 챕터는 그대로 열려 있고, 이어서 하기는 끼워 넣은 스테이지다
        assert client.get("/api/chapters/ch02").status_code == 200
        assert client.get("/api/chapters").json()["continue_stage_id"] == "ch01-s01a"
    app.state.play.engine.dispose()


def test_실제_콘텐츠_챕터_1_4에_수업과_끼워_넣은_스테이지(content_dir):
    chapters = {c.id: c for c in load_content(content_dir)}
    for chapter_id in ("ch01", "ch02", "ch03", "ch04"):
        chapter = chapters[chapter_id]
        assert 3 <= len(chapter.chapter.lesson) <= 5
        stages = chapter.stages
        assert len(stages) == 15
        inserted = [s for s in stages if s.id.endswith("a")]
        types = sorted(inserted_kind(s.stage) for s in inserted)
        assert types == ["blank", "change", "predict", "predict", "predict"]


def inserted_kind(stage) -> str:
    if stage.is_predict:
        return "predict"
    return next(c.kind for c in stage.checks if c.kind in ("blank", "change"))
