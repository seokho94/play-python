"""M16 숨은 맵: 스키마, 실행 작업, 판정, 상세 응답, 던전 규칙."""

import pytest
from conftest import make_stage
from pydantic import ValidationError

from play.content.loader import ContentError, load_content
from play.judge.service import build_job, judge_stage

PUBLIC = "#######\n#S..E.#\n#######\n"
# 같은 규칙(출구까지 직진)은 통하지만 공개 맵 순서(3칸)는 통하지 않는 맵
HIDDEN_LONG = "########\n#S....E#\n########\n"
HIDDEN_SHORT = "#####\n#SE.#\n#####\n"
SECRET_MAP = "########\n#S.C.E.#\n########\n"

EXIT = {"id": "exit", "kind": "game", "goal": "reach_exit"}


def grid_stage(hidden: list[str], checks=None, **grid):
    return make_stage(
        checks or [EXIT],
        type="grid",
        grid={"map": PUBLIC, "dir": "E", "max_actions": 20, "hidden_maps": hidden, **grid},
    )


HARDCODED = "move()\nmove()\nmove()\n"
GENERAL = "while not at_exit():\n    move()\n"


# ---- 스키마 ----


def test_숨은_맵은_3장까지():  # AC-01
    with pytest.raises(ValidationError):
        grid_stage([HIDDEN_LONG] * 4)


def test_숨은_맵도_맵_규칙을_지킨다():  # AC-01
    with pytest.raises(ValidationError) as info:
        grid_stage(["#####\n#..E#\n#####\n"])
    assert "숨은 맵 1: 시작 위치(S)는 정확히 1개여야 한다" in str(info.value)


def test_숨은_맵에도_목표_타일이_있어야_한다():  # AC-01
    coins = {"id": "coins", "kind": "game", "goal": "collect_all"}
    with pytest.raises(ValidationError) as info:
        make_stage(
            [EXIT, coins],
            type="grid",
            grid={
                "map": "#####\n#SCE#\n#####\n",
                "dir": "E",
                "max_actions": 9,
                "hidden_maps": [HIDDEN_LONG],
            },
        )
    assert "collect_all 목표에는 숨은 맵 1에도" in str(info.value)


# ---- 실행 작업 ----


def test_실행기_작업에는_공개_맵_한_장만_들어간다(settings):  # AC-03
    stage = grid_stage([SECRET_MAP])
    job = build_job(stage, GENERAL, settings)
    assert job.grid == {"map": PUBLIC, "dir": "E", "max_actions": 20}
    assert "S.C.E" not in job.model_dump_json()


# ---- 판정 ----


def test_공개_맵_순서만_적은_코드는_숨은_맵에서_실패한다(settings, executor):  # AC-04
    stage = grid_stage([HIDDEN_LONG, HIDDEN_SHORT])
    result = judge_stage(stage, HARDCODED, executor, settings)
    assert result.passed is False
    exit_check = result.checks[0]
    assert exit_check.passed is False
    assert exit_check.message.endswith("· 숨은 맵 0/2")
    # 재생은 공개 맵만: 공개 맵에서는 출구에 닿았다
    assert result.game["pos"] == [4, 1]


def test_일반_규칙은_모든_맵을_통과한다(settings, executor):  # AC-04
    stage = grid_stage([HIDDEN_LONG, HIDDEN_SHORT])
    result = judge_stage(stage, GENERAL, executor, settings)
    assert result.passed is True
    assert result.checks[0].message.endswith("· 숨은 맵 2/2")
    assert result.duration_ms > 0


def test_숨은_맵이_없으면_메시지가_그대로다(settings, executor):
    stage = grid_stage([])
    result = judge_stage(stage, GENERAL, executor, settings)
    assert result.passed is True
    assert "숨은 맵" not in result.checks[0].message


def test_공개_맵에서_실패하면_숨은_맵을_돌리지_않아도_실패(settings, executor):
    stage = grid_stage([HIDDEN_LONG])
    result = judge_stage(stage, "move()\n", executor, settings)
    assert result.passed is False


# ---- 상세 응답 ----


def test_스테이지_상세는_숨은_맵_대신_장_수만_보낸다(client, m2_settings):  # AC-05
    from play.content.sync import sync_content
    from play.db import make_engine, make_session_factory

    path = m2_settings.content_dir / "chapters" / "ch02" / "s02.yaml"
    text = path.read_text(encoding="utf-8").replace(
        "  max_actions: 10\n",
        "  max_actions: 10\n  hidden_maps:\n    - |\n"
        "      ########\n      #S.C..E#\n      ########\n",
    )
    path.write_text(text, encoding="utf-8")
    engine = make_engine(m2_settings.database_url)
    session = make_session_factory(engine)()
    sync_content(session, m2_settings.content_dir)
    session.close()
    engine.dispose()
    # 앞 챕터를 열어 둔다
    for stage_id, code in [
        ("ch01-s01", "print(1)"),
        (
            "ch01-s02",
            "def double(n):\n    return n * 2\nsecret = 'SECRET_VALUE_42'\n"
            "print('HIDDEN_OUTPUT_77')\n",
        ),
        ("ch02-s01", "print(1)"),
    ]:
        assert client.post(f"/api/stages/{stage_id}/submissions", json={"code": code}).json()[
            "passed"
        ]
    response = client.get("/api/stages/ch02-s02")
    data = response.json()
    assert data["hidden_maps"] == 1
    assert "hidden_maps" not in data["grid"]
    assert "S.C..E" not in response.text


# ---- 던전 규칙 ----


def test_던전_캐릭터_방은_숨은_맵이_필요하다(m2_settings):  # AC-02
    folder = m2_settings.content_dir / "dungeon" / "dg01"
    folder.mkdir(parents=True)
    (folder / "floor.yaml").write_text(
        "title: 층\nintro: 소개\nrecommended_chapter: 1\nboss: r01\n", encoding="utf-8"
    )
    (folder / "r01.yaml").write_text(
        "type: grid\ntitle: 방\ngoal: 출구\nconcept: 상황\nstarter_code: ''\n"
        "grid:\n  map: |\n    #####\n    #S.E#\n    #####\n  dir: E\n  max_actions: 10\n"
        "checks:\n  - id: exit\n    kind: game\n    goal: reach_exit\n"
        'hints: [힌트]\nsolution: "move()\\nmove()\\n"\n',
        encoding="utf-8",
    )
    with pytest.raises(ContentError) as info:
        load_content(m2_settings.content_dir)
    assert any("숨은 맵이 1장 이상" in m and "r01.yaml" in m for m in info.value.messages)
