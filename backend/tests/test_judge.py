"""판정 서비스."""

import json

import pytest
import yaml
from conftest import make_stage

from play.content.schema import Stage
from play.judge.service import build_job, judge_stage
from play.judge.stars import compute_stars


class ExplodingExecutor:
    """호출되면 실패한다: 실행기를 부르지 않아야 하는 경우를 확인한다."""

    def run(self, job):
        raise AssertionError("실행기를 호출하면 안 된다")


OUT = {"id": "out", "kind": "output", "expected": "3\n2\n"}


@pytest.mark.parametrize(
    ("code", "error_type", "line"),
    [
        ("print('a'", "SyntaxError", 1),
        ("if True:\nprint(1)", "IndentationError", 2),
        ("x = 1\nreturn x", "SyntaxError", 2),
    ],
)
def test_문법_오류는_실행하지_않는다(settings, code, error_type, line):  # AC-09
    result = judge_stage(make_stage([OUT]), code, ExplodingExecutor(), settings)
    assert result.status == "error"
    assert result.error.type == error_type
    assert result.error.line == line
    assert result.passed is False


def test_코드_크기_상한(settings):
    code = "x = 1\n" * 3000
    result = judge_stage(make_stage([OUT]), code, ExplodingExecutor(), settings)
    assert result.error.type == "CodeTooLarge"


@pytest.mark.parametrize(
    "code",
    [
        "print(3)\nprint(2)",
        "print('3   ')\nprint(2)\nprint()\nprint()",
        "import sys\nsys.stdout.write('3\\r\\n2\\r\\n')",
    ],
)
def test_출력_정규화(settings, executor, code):  # AC-10
    result = judge_stage(make_stage([OUT]), code, executor, settings)
    assert result.passed, result.checks[0].message


def test_출력_다른_줄_번호(settings, executor):  # AC-10
    result = judge_stage(make_stage([OUT]), "print(3)\nprint(4)", executor, settings)
    assert result.passed is False
    assert result.checks[0].message == "2번째 줄이 다르다"
    assert result.checks[0].expected == "3\n2\n"


def test_출력_줄_수_다름(settings, executor):
    result = judge_stage(make_stage([OUT]), "print(3)", executor, settings)
    assert "줄 수가 다르다" in result.checks[0].message


def test_show_expected_false면_기대_출력을_숨긴다(settings, executor):
    check = {**OUT, "show_expected": False}
    result = judge_stage(make_stage([check]), "print(1)", executor, settings)
    assert result.checks[0].expected is None


FUNC = {
    "id": "f",
    "kind": "function",
    "name": "double",
    "cases": [
        {"args": [2], "expected": 4},
        {"args": [5], "expected": 10},
        {"args": [123456], "expected": 246912, "hidden": True},
    ],
}


def test_함수_테스트_통과(settings, executor):  # AC-11
    result = judge_stage(make_stage([FUNC]), "def double(n):\n    return n * 2", executor, settings)
    assert result.passed
    assert [c.passed for c in result.checks[0].cases] == [True, True]


def test_숨은_케이스는_드러나지_않는다(settings, executor):  # AC-11
    code = "def double(n):\n    return 4 if n == 2 else 10 if n == 5 else 0"
    result = judge_stage(make_stage([FUNC]), code, executor, settings)
    assert result.passed is False
    assert "숨은 테스트 1개 실패" in result.checks[0].message
    dumped = result.model_dump_json()
    assert "123456" not in dumped
    assert "246912" not in dumped
    assert len(result.checks[0].cases) == 2


def test_함수가_없으면_실패(settings, executor):
    result = judge_stage(make_stage([FUNC]), "x = 1", executor, settings)
    case = result.checks[0].cases[0]
    assert case.passed is False
    assert "FunctionNotFound" in case.error


def test_케이스에_파이썬_표기를_함께_보낸다(settings, executor):  # M11 AC-03, AC-04
    check = {
        "id": "f",
        "kind": "function",
        "name": "div",
        "cases": [
            {"args": [6, 3], "expected": 2.0},
            {"args": ["a"], "kwargs": {"sep": None}, "expected": [True, "b"]},
        ],
    }
    code = "def div(a, b=1, sep=0):\n    return a // b if sep == 0 else [True, 'b']"
    result = judge_stage(make_stage([check]), code, executor, settings)
    first, second = result.checks[0].cases
    assert (first.args_repr, first.expected_repr, first.actual_repr) == ("6, 3", "2.0", "2")
    assert first.passed is True  # 실수 기대값은 정수도 허용한다(values.py)
    assert (second.args_repr, second.expected_repr) == ("'a', sep=None", "[True, 'b']")
    assert second.actual_repr == "[True, 'b']"


def test_호출이_실패하면_actual_repr은_없다(settings, executor):
    result = judge_stage(make_stage([FUNC]), "x = 1", executor, settings)
    assert result.checks[0].cases[0].actual_repr is None


def test_변수_상태_타입_구분(settings, executor):  # AC-12
    checks = [
        {"id": "a", "kind": "variable", "name": "a", "expected": True},
        {"id": "b", "kind": "variable", "name": "b", "expected": 3},
        {"id": "c", "kind": "variable", "name": "c", "expected": 0.3},
    ]
    result = judge_stage(make_stage(checks), "a = 1\nb = 3.0\nc = 0.1 + 0.2", executor, settings)
    assert [c.passed for c in result.checks] == [False, False, True]


def test_변수가_없으면_실패(settings, executor):
    check = {"id": "g", "kind": "variable", "name": "gold", "expected": 1}
    result = judge_stage(make_stage([check]), "x = 1", executor, settings)
    assert result.checks[0].message == "변수 gold가 없다"


@pytest.mark.parametrize(
    ("check", "code", "passed"),
    [
        ({"require": ["for"]}, "for i in range(3):\n    print(i)", True),
        ({"require": ["for"]}, "# for 문을 써야 한다\nprint('for')", False),
        ({"forbid": ["while"]}, "i = 0\nwhile i < 3:\n    i += 1", False),
        ({"require": ["call:print"]}, "print(1)", True),
        ({"require": ["fstring"]}, "x = 1\nprint(f'{x}')", True),
        ({"max_lines": 2}, "# 주석\n\nx = 1\nprint(x)", True),
        ({"max_lines": 2}, "x = 1\ny = 2\nprint(x + y)", False),
    ],
)
def test_코드_조건(settings, executor, check, code, passed):  # AC-13
    stage = make_stage(
        [{"id": "out", "kind": "output", "expected": ""}] + [{"id": "c", "kind": "code", **check}]
    )
    result = judge_stage(stage, code, executor, settings)
    assert result.checks[1].passed is passed, result.checks[1].message


def test_실행_에러여도_코드_조건은_판정한다(settings, executor):
    stage = make_stage([OUT, {"id": "c", "kind": "code", "require": ["for"]}])
    result = judge_stage(stage, "for i in range(1):\n    raise ValueError('x')", executor, settings)
    assert result.status == "error"
    assert result.checks[0].passed is False
    assert result.checks[1].passed is True


def test_기대값은_ExecJob에_들어가지_않는다(settings, content_dir):  # AC-14
    stage = make_stage(
        [
            {"id": "o", "kind": "output", "expected": "EXPECTED_OUTPUT_7731"},
            {
                "id": "f",
                "kind": "function",
                "name": "f",
                "cases": [{"args": [1], "expected": "EXPECTED_CASE_8842"}],
            },
            {"id": "v", "kind": "variable", "name": "v", "expected": "EXPECTED_VAR_9953"},
        ]
    )
    dumped = build_job(stage, "pass", settings).model_dump_json()
    assert "EXPECTED_" not in dumped
    # 실제 콘텐츠: ExecJob에 기대값 필드가 구조적으로 없어야 한다.
    # 짧은 숫자 기대 출력은 제한값 숫자와 겹치므로 문자열 포함 검사 대신 키를 본다
    paths = list(content_dir.glob("chapters/*/s*.yaml")) + list(
        content_dir.glob("dungeon/*/r*.yaml")
    )
    for path in sorted(paths):
        loaded = Stage.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
        job = json.loads(build_job(loaded, "pass", settings).model_dump_json())
        assert "expected" not in json.dumps(job), path
        # M17: 생성기 코드·시드는 실어도 되지만 기대값 키는 없다
        allowed = {"id", "name", "args", "kwargs", "generate", "gen_seed"}
        assert all(set(call) <= allowed for call in job["calls"])


@pytest.mark.parametrize(
    ("passed", "hints", "has_bonus", "bonus_passed", "stars"),
    [
        (False, 0, True, True, 0),
        (False, 0, False, False, 0),
        (True, 1, True, True, 2),  # 힌트를 열고 보너스를 채움(M9: 조건 2개 → 별 2개)
        (True, 0, True, False, 2),
        (True, 0, True, True, 3),
        (True, 0, False, False, 3),
        (True, 2, False, False, 2),
        (True, 1, True, False, 1),
    ],
)
def test_별점(passed, hints, has_bonus, bonus_passed, stars):  # AC-15
    assert compute_stars(passed, hints, has_bonus, bonus_passed) == stars


def test_별점_판정_연결(settings, executor):
    stage = make_stage([OUT, {"id": "b", "kind": "code", "max_lines": 1, "bonus": True}])
    code = "print(3)\nprint(2)"
    assert judge_stage(stage, code, executor, settings).stars == 2
    assert judge_stage(stage, code, executor, settings, hints_opened=1).stars == 1
    assert judge_stage(stage, "print('3\\n2')", executor, settings).stars == 3


GRID_MAP = "#######\n#S.M.E#\n#..C..#\n#######\n"


def grid_stage(checks: list[dict], max_actions: int = 30):
    return make_stage(
        checks, type="grid", grid={"map": GRID_MAP, "dir": "E", "max_actions": max_actions}
    )


EXIT = {"id": "exit", "kind": "game", "goal": "reach_exit"}
COINS = {"id": "coins", "kind": "game", "goal": "collect_all", "bonus": True}
MONSTER = {"id": "monster", "kind": "game", "goal": "defeat_all"}
# (1,1)→(2,1)→아래 (2,2)→오른쪽 (3,2) 동전→(4,2)→위 (4,1)→오른쪽 (5,1) 출구
GRID_SOLUTION = (
    "move()\nturn_right()\nmove()\nturn_left()\nmove()\npick()\nmove()\n"
    "turn_left()\nmove()\nturn_right()\nmove()\n"
)
FIGHT = "move()\nattack()\nmove()\nmove()\nmove()\n"


def test_게임_목표_통과(settings, executor):  # M3 AC-05
    result = judge_stage(grid_stage([EXIT, COINS]), GRID_SOLUTION, executor, settings)
    assert result.passed and result.stars == 3, [c.message for c in result.checks]
    assert [c.message for c in result.checks] == ["출구에 도착했다", "동전 1/1개를 모두 주웠다"]
    assert result.game["coins"] == [1, 1]
    assert result.events[-1]["pos"] == [5, 1]


def test_몬스터_처치(settings, executor):
    result = judge_stage(grid_stage([EXIT, MONSTER]), FIGHT, executor, settings)
    assert result.passed, [c.message for c in result.checks]
    assert result.checks[1].message == "몬스터 1/1마리를 모두 물리쳤다"


def test_출구에_가지_못하면_실패(settings, executor):
    result = judge_stage(grid_stage([EXIT]), "move()", executor, settings)
    assert result.passed is False
    assert result.checks[0].message == "출구에 도착하지 못했다(현재 위치 (2, 1))"


def test_보너스_실패면_별_2개(settings, executor):
    result = judge_stage(grid_stage([EXIT, MONSTER, COINS]), FIGHT, executor, settings)
    assert result.passed and result.stars == 2
    assert result.checks[2].message == "동전 0/1개를 주웠다"


def test_부딪히면_게임_조건_모두_실패(settings, executor):
    code = "move()\nmove()\n"  # 몬스터 칸으로 이동
    result = judge_stage(grid_stage([EXIT, MONSTER]), code, executor, settings)
    assert result.status == "ok" and result.passed is False
    assert all(c.message == "벽에 부딪혀 멈췄다(현재 위치 (2, 1))" for c in result.checks)
    assert result.game["stop_reason"] == "bump"
    assert result.events[-1]["bump"] is True


def test_행동_수_초과(settings, executor):
    result = judge_stage(
        grid_stage([EXIT], max_actions=5), "while True:\n    turn_left()", executor, settings
    )
    assert result.checks[0].message == "행동 수 5을 넘었다"
    assert result.game["actions"] == 5


def test_문제_풀이형은_게임_결과가_없다(settings, executor):
    result = judge_stage(make_stage([OUT]), "print(3)\nprint(2)", executor, settings)
    assert result.events is None and result.game is None


def test_grid_ExecJob에_목표는_없다(settings):
    job = build_job(grid_stage([EXIT, COINS]), "pass", settings)
    assert job.grid == {"map": GRID_MAP, "dir": "E", "max_actions": 30}
    assert "reach_exit" not in job.model_dump_json()
