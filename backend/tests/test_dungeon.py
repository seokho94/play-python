"""M15 던전: 로더 규칙, 영역별 잠금·기록, 던전 API, 다음 방, 마이그레이션."""

from pathlib import Path

import pytest
from conftest import write_test_content
from fastapi.testclient import TestClient

from play.content.loader import ContentError, load_content

OUT_ROOM = """\
type: quiz
title: {title}
goal: {answer}을 출력하라
concept: 상황 설명
starter_code: ""
checks:
  - id: out
    kind: output
    expected: "{answer}"
hints: [방향 힌트]
solution: print({answer})
"""

FUNC_ROOM = """\
type: quiz
title: 두 배
goal: double을 만들어라
concept: 상황 설명
starter_code: "def double(n):\\n    return 0\\n"
checks:
  - id: f
    kind: function
    name: double
    cases:
      - {args: [2], expected: 4}
      - {args: [0], expected: 0, hidden: true}
      - {args: [-3], expected: -6, hidden: true}
      - {args: [10], expected: 20, hidden: true}
hints: [곱하기]
solution: |
  def double(n):
      return n * 2
"""

FLOOR = """\
title: {title}
intro: 소개
recommended_chapter: {rec}
boss: {boss}
"""


def write_dungeon(root: Path) -> None:
    """dg01: r01(출력 1), r02(함수), r03(보스, 출력 3). dg02: r01(출력 7), r02(보스, 출력 8)."""
    floors = {
        "dg01": (
            FLOOR.format(title="지하 서고", rec=3, boss="r03"),
            {
                "r01": OUT_ROOM.format(title="첫 방", answer=1),
                "r02": FUNC_ROOM,
                "r03": OUT_ROOM.format(title="보스", answer=3),
            },
        ),
        "dg02": (
            FLOOR.format(title="문자의 미궁", rec=4, boss="r02"),
            {
                "r01": OUT_ROOM.format(title="둘째 층 방", answer=7),
                "r02": OUT_ROOM.format(title="둘째 층 보스", answer=8),
            },
        ),
    }
    for floor_id, (floor_text, rooms) in floors.items():
        folder = root / "dungeon" / floor_id
        folder.mkdir(parents=True)
        (folder / "floor.yaml").write_text(floor_text, encoding="utf-8")
        for name, text in rooms.items():
            (folder / f"{name}.yaml").write_text(text, encoding="utf-8")


@pytest.fixture
def dungeon_settings(m2_settings):
    write_dungeon(m2_settings.content_dir)
    return m2_settings


@pytest.fixture
def dungeon_client(dungeon_settings):
    from play.api.app import create_app
    from play.content.sync import sync_content
    from play.db import make_engine, make_session_factory, upgrade_db

    upgrade_db(dungeon_settings.database_url)
    engine = make_engine(dungeon_settings.database_url)
    session = make_session_factory(engine)()
    sync_content(session, dungeon_settings.content_dir)
    session.close()
    engine.dispose()
    app = create_app(dungeon_settings)
    with TestClient(app) as client:
        yield client
    app.state.play.engine.dispose()


def submit(client, stage_id: str, code: str) -> dict:
    response = client.post(f"/api/stages/{stage_id}/submissions", json={"code": code})
    assert response.status_code == 200, response.text
    return response.json()


DOUBLE = "def double(n):\n    return n * 2\n"


# ---- 로더 ----


def test_던전_층과_방을_학교_뒤에_읽는다(dungeon_settings):
    chapters = load_content(dungeon_settings.content_dir)
    assert [c.id for c in chapters] == ["ch01", "ch02", "dg01", "dg02"]
    assert [c.area for c in chapters] == ["school", "school", "dungeon", "dungeon"]
    assert [s.id for s in chapters[2].stages] == ["dg01-r01", "dg01-r02", "dg01-r03"]
    assert chapters[2].chapter.boss == "r03"


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda t: t.replace("hints: [방향 힌트]", "hints: [하나, 둘]"), "힌트가 정확히 1개"),
        (
            lambda t: t.replace('    expected: "1"', '    expected: "1"\n    bonus: true').replace(
                "checks:\n", "checks:\n  - id: base\n    kind: code\n    require: [for]\n"
            ),
            "보너스 조건을 쓰지 않는다",
        ),
    ],
    ids=["힌트 2개", "보너스"],
)
def test_던전_방_규칙_위반은_오류(dungeon_settings, change, message):  # AC-02
    path = dungeon_settings.content_dir / "dungeon" / "dg01" / "r01.yaml"
    path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")
    with pytest.raises(ContentError) as info:
        load_content(dungeon_settings.content_dir)
    assert any(message in m and "r01.yaml" in m for m in info.value.messages)


def test_던전_함수_테스트는_숨은_케이스가_3개_이상(dungeon_settings):  # AC-02
    path = dungeon_settings.content_dir / "dungeon" / "dg01" / "r02.yaml"
    text = path.read_text(encoding="utf-8").replace(
        "      - {args: [10], expected: 20, hidden: true}\n", ""
    )
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ContentError) as info:
        load_content(dungeon_settings.content_dir)
    assert any("숨은 케이스가 3개 이상" in m and "(현재 2개)" in m for m in info.value.messages)


def test_보스_파일이_없으면_오류(dungeon_settings):  # AC-02
    (dungeon_settings.content_dir / "dungeon" / "dg02" / "r02.yaml").unlink()
    with pytest.raises(ContentError) as info:
        load_content(dungeon_settings.content_dir)
    assert any("보스 방 파일 r02.yaml이 없다" in m for m in info.value.messages)


def test_던전_폴더가_없어도_된다(m2_settings):
    chapters = load_content(m2_settings.content_dir)
    assert all(c.area == "school" for c in chapters)


# ---- 학교는 그대로 ----


def test_학교_잠금_별_합계_이어서_하기는_던전과_따로다(dungeon_client):  # AC-03
    before = dungeon_client.get("/api/chapters").json()
    assert [c["id"] for c in before["chapters"]] == ["ch01", "ch02"]
    assert before["continue_stage_id"] == "ch01-s01"
    submit(dungeon_client, "dg01-r01", "print(1)")
    after = dungeon_client.get("/api/chapters").json()
    assert after["total_stars"] == 0
    assert after["continue_stage_id"] == "ch01-s01"
    assert [c["locked"] for c in after["chapters"]] == [False, True]
    assert after["dungeon"] == {
        "rooms_total": 5,
        "rooms_cleared": 1,
        "bosses_total": 2,
        "bosses_defeated": 0,
    }
    # 학교 마지막 스테이지 다음은 던전이 아니다
    assert dungeon_client.get("/api/stages/ch01-s01").json()["next_stage_id"] == "ch01-s02"


def test_층_ID와_챕터_ID는_서로의_경로에서_404(dungeon_client):
    assert dungeon_client.get("/api/chapters/dg01").status_code == 404
    assert dungeon_client.get("/api/dungeon/ch01").status_code == 404
    assert dungeon_client.get("/api/dungeon/dg99").status_code == 404


# ---- 던전 잠금·기록 ----


def test_층은_모두_열리고_보스는_일반_방을_깬_뒤_열린다(dungeon_client):  # AC-04
    data = dungeon_client.get("/api/dungeon").json()
    assert [(f["id"], f["number"], f["recommended_chapter"]) for f in data["floors"]] == [
        ("dg01", 1, 3),
        ("dg02", 2, 4),
    ]
    rooms = dungeon_client.get("/api/dungeon/dg01").json()["rooms"]
    assert [(r["id"], r["state"], r["is_boss"]) for r in rooms] == [
        ("dg01-r01", "open", False),
        ("dg01-r02", "open", False),
        ("dg01-r03", "locked", True),
    ]
    for path in ("/api/stages/dg01-r03", "/api/stages/dg01-r03/hints/next"):
        method = dungeon_client.post if path.endswith("next") else dungeon_client.get
        assert method(path).status_code == 403
    blocked = dungeon_client.post("/api/stages/dg01-r03/submissions", json={"code": "print(3)"})
    assert blocked.status_code == 403
    # 둘째 방부터 풀어도 된다(자유 순서)
    submit(dungeon_client, "dg01-r02", DOUBLE)
    submit(dungeon_client, "dg01-r01", "print(1)")
    rooms = dungeon_client.get("/api/dungeon/dg01").json()["rooms"]
    assert rooms[2]["state"] == "open"


def test_스테이지_응답에_영역과_층_번호(dungeon_client):
    stage = dungeon_client.get("/api/stages/dg02-r01").json()
    assert (stage["area"], stage["is_boss"], stage["chapter_position"]) == ("dungeon", False, 2)
    assert stage["hints_total"] == 1
    school = dungeon_client.get("/api/stages/ch01-s01").json()
    assert (school["area"], school["is_boss"], school["chapter_position"]) == ("school", False, 1)


def test_다음_방과_층_기록(dungeon_client):  # AC-05, AC-06
    first = submit(dungeon_client, "dg01-r01", "print(1)")
    assert first["area"] == "dungeon"
    assert first["next_stage_id"] == "dg01-r02"
    assert first["floor"] == {
        "id": "dg01",
        "number": 1,
        "title": "지하 서고",
        "boss_defeated": False,
        "conquered": False,
        "rooms_cleared": 1,
        "rooms_total": 3,
    }
    # 마지막 일반 방을 깨면 이번에 열린 보스가 다음이다
    second = submit(dungeon_client, "dg01-r02", DOUBLE)
    assert second["next_stage_id"] == "dg01-r03"
    boss = submit(dungeon_client, "dg01-r03", "print(3)")
    assert boss["is_boss"] is True
    assert boss["next_stage_id"] is None
    assert (boss["floor"]["boss_defeated"], boss["floor"]["conquered"]) == (True, True)
    floor = dungeon_client.get("/api/dungeon").json()["floors"][0]
    assert (floor["rooms_perfect"], floor["boss_defeated"], floor["conquered"]) == (3, True, True)


def test_힌트를_열면_클리어지만_완벽은_아니다(dungeon_client):  # AC-05
    dungeon_client.post("/api/stages/dg02-r01/hints/next")
    result = submit(dungeon_client, "dg02-r01", "print(7)")
    assert (result["passed"], result["stars"]) == (True, 2)
    room = dungeon_client.get("/api/dungeon/dg02").json()["rooms"][0]
    assert (room["state"], room["perfect"]) == ("cleared", False)
    boss = submit(dungeon_client, "dg02-r02", "print(8)")
    assert (boss["floor"]["boss_defeated"], boss["floor"]["conquered"]) == (True, False)


def test_다음_방은_지금_방_뒤부터_돌며_찾는다(dungeon_client):  # AC-06
    submit(dungeon_client, "dg01-r02", DOUBLE)
    result = submit(dungeon_client, "dg01-r02", DOUBLE)
    assert result["next_stage_id"] == "dg01-r01"


# ---- 마이그레이션 ----


def test_마이그레이션_0003은_진행이_있는_DB에서_기존_챕터를_school로(tmp_path, settings):  # AC-09
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import text

    from play.config import BACKEND_DIR
    from play.content.sync import sync_content
    from play.db import make_engine, make_session_factory

    content = write_test_content(tmp_path / "content")
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "0002")
    engine = make_engine(url)
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO chapters (id, position, data, version, active) "
                "VALUES ('ch01', 0, '{}', 'v', 1)"
            )
        )
        conn.execute(
            text(
                "INSERT INTO stages (id, chapter_id, position, type, data, version, active, "
                "updated_at) VALUES ('ch01-s01', 'ch01', 0, 'quiz', '{}', 'v', 1, "
                "'2026-12-23 00:00:00')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO users (kind, display_name, created_at, claimable) "
                "VALUES ('guest', '게스트', '2026-12-23 00:00:00', 0)"
            )
        )
        conn.execute(
            text(
                "INSERT INTO progress (user_id, stage_id, cleared, best_stars, hints_opened, "
                "updated_at) VALUES (1, 'ch01-s01', 1, 3, 0, '2026-12-23 00:00:00')"
            )
        )
    command.upgrade(config, "head")
    with engine.connect() as conn:
        assert conn.execute(text("SELECT area FROM chapters")).scalar_one() == "school"
        assert conn.execute(text("SELECT best_stars FROM progress")).scalar_one() == 3
    session = make_session_factory(engine)()
    write_dungeon(content)
    sync_content(session, content)
    areas = dict(session.execute(text("SELECT id, area FROM chapters")).all())
    assert areas == {"ch01": "school", "ch02": "school", "dg01": "dungeon", "dg02": "dungeon"}
    session.close()
    engine.dispose()
