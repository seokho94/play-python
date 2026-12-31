"""M20 새 스테이지 유형: 예측·빈칸·고치기. 형식 규칙, 판정, 별점, 콘텐츠 검사, API, 마이그레이션."""

import shutil
from dataclasses import replace
from pathlib import Path

import pytest
from conftest import make_stage
from fastapi.testclient import TestClient

from play.config import REPO_ROOT
from play.content.check import check_content
from play.content.loader import ContentError, load_content, load_stage_file
from play.content.schema import ChangeCheck, Stage
from play.judge.service import judge_stage
from play.judge.stars import compute_predict_stars
from play.judge.template_checks import (
    CHANGED_OUTSIDE,
    FILLED,
    UNFILLED,
    changed_lines,
    evaluate_blank,
    evaluate_change,
)

# ---- 견본 스테이지(정의서 8절). M21 콘텐츠 작성의 본보기다 ----

PREDICT = """\
type: predict
title: 몇 번 외치나
goal: 코드를 실행하면 무엇이 출력될지 골라라.
concept: |
  `range(1, 4)`는 1, 2, 3을 만든다. 끝 값 4는 들어가지 않는다.
starter_code: |
  for i in range(1, 4):
      print("야호", i)
choices:
  - "야호 1\\n야호 2\\n야호 3\\n"
  - "야호 1\\n야호 2\\n야호 3\\n야호 4\\n"
  - "야호 0\\n야호 1\\n야호 2\\n"
answer: 0
explain: 끝 값 4는 포함하지 않으므로 `i`는 1, 2, 3이다.
hints:
  - "`range`의 끝 값이 포함되는지 생각한다."
"""

BLANK = """\
type: quiz
title: 다섯 번 외치기
goal: 빈칸을 채워 `야호`를 다섯 번 출력하라.
concept: |
  `range(n)`은 0부터 n-1까지 n개의 수를 만든다.
starter_code: |
  for i in range(___):
      print("야호")
checks:
  - id: out
    kind: output
    expected: "야호\\n야호\\n야호\\n야호\\n야호\\n"
  - id: blank
    kind: blank
hints:
  - 반복할 횟수를 넣는다.
solution: |
  for i in range(5):
      print("야호")
"""

CHANGE = """\
type: quiz
title: 거꾸로 세기
goal: 코드를 한 줄만 바꿔 3, 2, 1을 출력하라.
concept: |
  `range(시작, 끝, 간격)`의 간격이 음수면 거꾸로 센다.
starter_code: |
  for i in range(1, 4):
      print(i)
checks:
  - id: out
    kind: output
    expected: "3\\n2\\n1\\n"
  - id: change
    kind: change
    max_lines: 1
hints:
  - "`range(3, 0, -1)`"
solution: |
  for i in range(3, 0, -1):
      print(i)
"""


def write_types_content(root: Path) -> Path:
    """ch01: s01 예측, s02 빈칸, s03 고치기."""
    folder = root / "chapters" / "ch01"
    folder.mkdir(parents=True)
    (folder / "chapter.yaml").write_text("title: 새 유형\nintro: 소개\n", encoding="utf-8")
    for name, text in {"s01": PREDICT, "s02": BLANK, "s03": CHANGE}.items():
        (folder / f"{name}.yaml").write_text(text, encoding="utf-8")
    shutil.copyfile(REPO_ROOT / "content" / "errors.yaml", root / "errors.yaml")
    shutil.copyfile(REPO_ROOT / "content" / "misconceptions.yaml", root / "misconceptions.yaml")
    return root


def write_stage(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "s01.yaml"
    path.write_text(text, encoding="utf-8")
    return path


# ---- 형식 규칙(AC-01) ----


def test_견본_스테이지를_읽는다(tmp_path):
    for text in (PREDICT, BLANK, CHANGE):
        load_stage_file(write_stage(tmp_path, text))


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda t: t.replace("answer: 0", "answer: 3"), "answer는 0 이상 2 이하"),
        (
            lambda t: t.replace('  - "야호 0\\n야호 1\\n야호 2\\n"\n', ""),
            None,  # 선택지 2개는 허용
        ),
        (
            lambda t: t.replace(
                '  - "야호 0\\n야호 1\\n야호 2\\n"\n', '  - "야호 1\\n야호 2\\n야호 3"\n'
            ),
            "choices 0번과 2번이 같은 출력",
        ),
        (lambda t: t + "solution: print(1)\n", "predict 유형에는 solution"),
        (lambda t: t + "checks:\n  - {id: o, kind: output, expected: '1'}\n", "checks"),
        (lambda t: t.replace("answer: 0\n", ""), "answer는"),
    ],
)
def test_예측_형식_규칙(tmp_path, change, message):
    text = change(PREDICT)
    if message is None:
        load_stage_file(write_stage(tmp_path, text))
        return
    with pytest.raises(ContentError) as info:
        load_stage_file(write_stage(tmp_path, text))
    assert message in "\n".join(info.value.messages)


def test_예측_선택지_수와_설명():
    base = {
        "type": "predict",
        "title": "t",
        "goal": "g",
        "concept": "c",
        "starter_code": "print(1)",
        "hints": ["h"],
        "answer": 0,
        "explain": "e",
    }
    with pytest.raises(ValueError, match="choices가 2~4개"):
        Stage.model_validate({**base, "choices": ["1"]})
    with pytest.raises(ValueError, match="choices가 2~4개"):
        Stage.model_validate({**base, "choices": ["1", "2", "3", "4", "5"]})
    with pytest.raises(ValueError, match="explain"):
        Stage.model_validate({**base, "choices": ["1", "2"], "explain": " "})
    with pytest.raises(ValueError, match="starter_code"):
        Stage.model_validate({**base, "choices": ["1", "2"], "starter_code": ""})


def test_예측_필드는_다른_유형에_쓰지_않는다():
    with pytest.raises(ValueError, match="choices 필드는 predict 유형에서만"):
        make_stage([{"id": "o", "kind": "output", "expected": "1"}], choices=["1", "2"])


def test_다른_유형은_checks와_solution이_필요하다():
    with pytest.raises(ValueError, match="checks"):
        make_stage([])
    data = make_stage([{"id": "o", "kind": "output", "expected": "1"}]).model_dump()
    del data["solution"]
    with pytest.raises(ValueError, match="solution"):
        Stage.model_validate({k: v for k, v in data.items() if v is not None})


@pytest.mark.parametrize(
    ("checks", "starter", "message"),
    [
        (
            [{"id": "b", "kind": "blank"}, {"id": "o", "kind": "output", "expected": "1"}],
            "x",
            "빈칸(___)",
        ),
        ([{"id": "b", "kind": "blank"}], "print(___)", "함께 쓴다"),
        (
            [
                {"id": "b", "kind": "blank"},
                {"id": "o", "kind": "output", "expected": "1", "bonus": True},
            ],
            "print(___)",
            "함께 쓴다",
        ),
        (
            [
                {"id": "b", "kind": "blank", "bonus": True},
                {"id": "o", "kind": "output", "expected": "1"},
            ],
            "print(___)",
            "보너스로 쓸 수 없다",
        ),
    ],
)
def test_빈칸_형식_규칙(checks, starter, message):
    with pytest.raises(ValueError, match=message.replace("(", r"\(").replace(")", r"\)")):
        make_stage(checks, starter_code=starter)


def test_고치기_max_lines는_1_이상():
    with pytest.raises(ValueError):
        make_stage(
            [
                {"id": "c", "kind": "change", "max_lines": 0},
                {"id": "o", "kind": "output", "expected": "1"},
            ]
        )


def test_던전_방에는_예측을_쓰지_않는다(tmp_path):
    write_types_content(tmp_path)
    floor = tmp_path / "dungeon" / "dg01"
    floor.mkdir(parents=True)
    (floor / "floor.yaml").write_text(
        "title: 층\nintro: 소개\nrecommended_chapter: 1\nboss: r01\n", encoding="utf-8"
    )
    (floor / "r01.yaml").write_text(PREDICT, encoding="utf-8")
    with pytest.raises(ContentError) as info:
        load_content(tmp_path)
    assert any("predict 유형을 쓰지 않는다" in m for m in info.value.messages)


# ---- 빈칸·고치기 판정(AC-02) ----


@pytest.mark.parametrize(
    ("code", "ok", "message"),
    [
        ("for i in range(5):\n    print('a')\n", True, FILLED),
        ("for i in range(5):   \n    print('a')\n\n\n", True, FILLED),  # 줄 끝 공백·끝 빈 줄
        ("for i in range(___):\n    print('a')\n", False, UNFILLED),
        ("for i in range():\n    print('a')\n", False, CHANGED_OUTSIDE),  # 빈칸 자리가 비었다
        ("for j in range(5):\n    print('a')\n", False, CHANGED_OUTSIDE),
        ("for i in range(5):\n    print('a')\nprint('b')\n", False, CHANGED_OUTSIDE),
        ("for i in range(5\n):\n    print('a')\n", False, CHANGED_OUTSIDE),  # 빈칸에 줄바꿈
    ],
)
def test_빈칸_판정(code, ok, message):
    assert evaluate_blank("for i in range(___):\n    print('a')\n", code) == (ok, message)


def test_한_줄에_빈칸_여러_개():
    starter = "print(___ + ___)\n"
    assert evaluate_blank(starter, "print(1 + 2)\n") == (True, FILLED)
    assert evaluate_blank(starter, "print(1 - 2)\n")[0] is False
    assert evaluate_blank(starter, "print(1 + ___)\n") == (False, UNFILLED)


@pytest.mark.parametrize(
    ("code", "count"),
    [
        ("a = 1\nb = 2\nc = 3\n", 0),
        ("a = 1\nb = 20\nc = 3\n", 1),  # 고침
        ("a = 1\nb = 2\nx = 0\nc = 3\n", 1),  # 더함
        ("a = 1\nc = 3\n", 1),  # 지움
        ("a = 10\nb = 20\nc = 3\nd = 4\n", 3),  # 고침 2 + 더함 1
        ("a = 1   \nb = 2\nc = 3\n\n", 0),  # 줄 끝 공백·끝 빈 줄
    ],
)
def test_바꾼_줄_수(code, count):
    assert changed_lines("a = 1\nb = 2\nc = 3\n", code) == count


def test_고치기_판정_메시지():
    check = ChangeCheck(id="c", kind="change", max_lines=1)
    starter = "a = 1\nb = 2\n"
    assert evaluate_change(check, starter, "a = 5\nb = 2\n") == (True, "1줄 바꿨다(최대 1줄)")
    assert evaluate_change(check, starter, "a = 5\nb = 6\n") == (
        False,
        "2줄 바꿨다. 1줄까지만 바꾼다",
    )


def test_빈칸_스테이지_판정(tmp_path, executor, settings):
    stage = load_stage_file(write_stage(tmp_path, BLANK)).stage
    solution = judge_stage(stage, stage.solution, executor, settings)
    assert solution.passed and solution.stars == 3
    # 빈칸 밖을 바꿔 같은 출력을 내도 실패한다
    cheat = 'for i in range(5):\n    print("야호")\nx = 1\n'
    result = judge_stage(stage, cheat, executor, settings)
    blank = next(c for c in result.checks if c.id == "blank")
    assert not result.passed and blank.message == CHANGED_OUTSIDE
    assert next(c for c in result.checks if c.id == "out").passed


def test_고치기_스테이지_판정(tmp_path, executor, settings):
    stage = load_stage_file(write_stage(tmp_path, CHANGE)).stage
    assert judge_stage(stage, stage.solution, executor, settings).stars == 3
    rewrite = "print(3)\nprint(2)\nprint(1)\n"
    result = judge_stage(stage, rewrite, executor, settings)
    assert not result.passed
    assert next(c for c in result.checks if c.id == "change").message.startswith("3줄 바꿨다")


# ---- 예측 별점(AC-03) ----


@pytest.mark.parametrize(
    ("correct", "hints", "first", "stars"),
    [
        (True, 0, True, 3),
        (True, 1, True, 2),
        (True, 0, False, 2),
        (True, 1, False, 1),
        (False, 0, True, 0),
    ],
)
def test_예측_별점(correct, hints, first, stars):
    assert compute_predict_stars(correct, hints, first) == stars


# ---- 콘텐츠 검사(AC-04) ----


def test_견본_콘텐츠_검사_통과(tmp_path, executor, settings):
    report = check_content(write_types_content(tmp_path), executor, settings)
    assert report.ok, [(s.stage_id, s.problems) for s in report.stages] + report.load_errors


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (
            lambda t: t.replace("answer: 0", "answer: 1"),
            "예측 정답(choices 1번)이 실제 출력과 다르다",
        ),
        (
            lambda t: t.replace('print("야호", i)', 'print("야호", i)\n  print(1 / 0)'),
            "정상으로 끝나지 않는다",
        ),
    ],
)
def test_예측_콘텐츠_검사가_잘못을_잡는다(tmp_path, executor, settings, change, problem):
    root = write_types_content(tmp_path)
    (root / "chapters" / "ch01" / "s01.yaml").write_text(change(PREDICT), encoding="utf-8")
    report = check_content(root, executor, settings)
    problems = next(s for s in report.stages if s.stage_id == "ch01-s01").problems
    assert any(problem in p for p in problems), problems


def test_오답_선택지가_실제_출력과_같으면_잡는다(tmp_path, executor, settings):
    # 같은 출력 선택지는 형식 규칙이 막으므로, 정답 번호를 오답 쪽으로 옮겨 확인한다
    root = write_types_content(tmp_path)
    text = PREDICT.replace("answer: 0", "answer: 2")
    (root / "chapters" / "ch01" / "s01.yaml").write_text(text, encoding="utf-8")
    report = check_content(root, executor, settings)
    problems = next(s for s in report.stages if s.stage_id == "ch01-s01").problems
    assert "선택지 0번이 실제 출력과 같다(오답이어야 한다)" in problems


# ---- API(AC-05, AC-06) ----


@pytest.fixture
def types_client(settings, tmp_path):
    from play.api.app import create_app
    from play.content.sync import sync_content
    from play.db import make_engine, make_session_factory, upgrade_db

    content = write_types_content(tmp_path / "content")
    db_url = f"sqlite:///{(tmp_path / 'play.db').as_posix()}"
    types_settings = replace(settings, content_dir=content, database_url=db_url)
    upgrade_db(db_url)
    engine = make_engine(db_url)
    session = make_session_factory(engine)()
    sync_content(session, content)
    session.close()
    engine.dispose()
    app = create_app(types_settings)
    with TestClient(app) as client:
        yield client
    app.state.play.engine.dispose()


def answer(client, choice: int, stage_id: str = "ch01-s01"):
    return client.post(f"/api/stages/{stage_id}/answers", json={"choice": choice})


def test_예측_상세에_정답과_설명이_없다(types_client):
    response = types_client.get("/api/stages/ch01-s01")
    data = response.json()
    assert data["type"] == "predict"
    assert len(data["choices"]) == 3
    assert data["checks"] == []
    assert "answer" not in data and "explain" not in data
    assert "포함하지 않으므로" not in response.text


def test_틀린_답에는_정답_정보가_없다(types_client):
    response = answer(types_client, 1)
    data = response.json()
    assert response.status_code == 200
    assert data["correct"] is False and data["stars"] == 0
    assert data["output"] is None and data["explain"] is None
    assert "포함하지 않으므로" not in response.text
    assert data["progress"] == {"cleared": False, "best_stars": 0}


def test_첫_답에_맞히면_별_3(types_client):
    data = answer(types_client, 0).json()
    assert data["correct"] and data["first_try"] and data["stars"] == 3
    assert data["output"].startswith("야호 1") and "포함하지 않으므로" in data["explain"]
    assert data["progress"] == {"cleared": True, "best_stars": 3}
    assert data["next_stage_id"] == "ch01-s02"
    # 다시 답하면 첫 답이 아니다. 최고 별점은 그대로
    again = answer(types_client, 0).json()
    assert again["first_try"] is False and again["stars"] == 2
    assert again["progress"]["best_stars"] == 3


def test_틀린_뒤_맞히면_첫_답이_아니다(types_client):
    answer(types_client, 2)
    data = answer(types_client, 0).json()
    assert data["correct"] and not data["first_try"] and data["stars"] == 2


def test_힌트를_열고_맞히면_별_2(types_client):
    types_client.post("/api/stages/ch01-s01/hints/next")
    data = answer(types_client, 0).json()
    assert data["stars"] == 2 and data["hints_opened"] == 1


def test_예측_답_기록(types_client):
    answer(types_client, 2)
    answer(types_client, 0)
    rows = types_client.get("/api/stages/ch01-s01/submissions").json()["submissions"]
    assert [(r["choice"], r["passed"]) for r in rows] == [(0, True), (2, False)]


def test_예측_스테이지_막힌_경로(types_client):
    code = {"code": "print(1)"}
    assert types_client.post("/api/stages/ch01-s01/runs", json=code).status_code == 409
    assert types_client.post("/api/stages/ch01-s01/submissions", json=code).status_code == 400
    assert types_client.put("/api/stages/ch01-s01/draft", json=code).status_code == 400
    assert answer(types_client, 3).status_code == 422
    # 맞힌 뒤에는 실행해 볼 수 있다. 작성 중 코드는 저장하지 않는다
    answer(types_client, 0)
    run = types_client.post("/api/stages/ch01-s01/runs", json={"code": "print('바꿈')"})
    assert run.status_code == 200 and run.json()["stdout"] == "바꿈\n"
    assert types_client.get("/api/stages/ch01-s01").json()["draft_code"] is None


def test_예측이_아닌_스테이지에_답하면_400(types_client):
    answer(types_client, 0)
    assert answer(types_client, 0, "ch01-s02").status_code == 400


def test_잠긴_예측_다음_스테이지는_403(types_client):
    assert types_client.get("/api/stages/ch01-s02").status_code == 403


def test_빈칸_고치기_공개_조건(types_client):
    answer(types_client, 0)
    blank = types_client.get("/api/stages/ch01-s02").json()
    assert {"id": "blank", "kind": "blank", "bonus": False} in blank["checks"]
    solution = 'for i in range(5):\n    print("야호")\n'
    result = types_client.post("/api/stages/ch01-s02/submissions", json={"code": solution})
    assert result.json()["stars"] == 3
    change = types_client.get("/api/stages/ch01-s03").json()
    assert {"id": "change", "kind": "change", "bonus": False, "max_lines": 1} in change["checks"]


# ---- 마이그레이션(AC-07) ----


def test_마이그레이션_0004는_제출이_있는_DB에서_choice를_null로(tmp_path):
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import text

    from play.config import BACKEND_DIR
    from play.db import make_engine

    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "0003")
    engine = make_engine(url)
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO chapters (id, position, data, version, active, area) "
                "VALUES ('ch01', 0, '{}', 'v', 1, 'school')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO stages (id, chapter_id, position, type, data, version, active, "
                "updated_at) VALUES ('ch01-s01', 'ch01', 0, 'quiz', '{}', 'v', 1, "
                "'2026-12-24 00:00:00')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO users (kind, display_name, created_at, claimable) "
                "VALUES ('guest', '게스트', '2026-12-24 00:00:00', 0)"
            )
        )
        conn.execute(
            text(
                "INSERT INTO progress (user_id, stage_id, cleared, best_stars, hints_opened, "
                "updated_at) VALUES (1, 'ch01-s01', 1, 3, 0, '2026-12-24 00:00:00')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO submissions (user_id, stage_id, stage_version, code, status, passed, "
                "stars, result, duration_ms, created_at) VALUES (1, 'ch01-s01', 'v', 'print(1)', "
                "'ok', 1, 3, '{}', 5, '2026-12-24 00:00:00')"
            )
        )
    command.upgrade(config, "head")
    with engine.connect() as conn:
        assert conn.execute(text("SELECT choice FROM submissions")).scalar_one() is None
        assert conn.execute(text("SELECT best_stars FROM progress")).scalar_one() == 3
    engine.dispose()
