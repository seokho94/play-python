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
    # 예시 스테이지: 코드에 기대값이 없을 때 ExecJob 어디에도 기대값이 없어야 한다
    for path in sorted(content_dir.glob("chapters/*/s*.yaml")):
        loaded = Stage.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
        job_json = build_job(loaded, "pass", settings).model_dump_json()
        for check in loaded.checks:
            if check.kind == "output":
                assert check.expected.strip() not in job_json
            if check.kind == "variable" and isinstance(check.expected, str):
                assert json.dumps(check.expected, ensure_ascii=False) not in job_json


@pytest.mark.parametrize(
    ("passed", "hints", "has_bonus", "bonus_passed", "stars"),
    [
        (False, 0, True, True, 0),
        (True, 1, True, True, 1),
        (True, 0, True, False, 2),
        (True, 0, True, True, 3),
        (True, 0, False, False, 3),
        (True, 2, False, False, 1),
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
