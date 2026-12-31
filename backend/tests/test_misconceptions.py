"""오개념 피드백(M23 AC-01~05)."""

import ast

import pytest
from sqlalchemy import select

from play.config import REPO_ROOT
from play.content.loader import ContentError
from play.content.misconceptions import MAX_SHOWN, describe, load_misconceptions
from play.executor.base import ExecError
from play.judge.misconceptions import KEYS, Found, PublicCase, PublicCheck, detect
from play.models import Submission

GUIDES = load_misconceptions(REPO_ROOT / "content" / "misconceptions.yaml")


def keys(code: str, **fields) -> list[str]:
    return [f.key for f in detect(ast.parse(code), status=fields.pop("status", "ok"), **fields)]


def function_check(name: str, *cases: PublicCase, passed: bool = False) -> PublicCheck:
    return PublicCheck(kind="function", passed=passed, function_name=name, cases=cases)


def case(expected, actual, passed=False, error=None) -> PublicCase:
    return PublicCase(expected=expected, actual=actual, passed=passed, error=error)


# ---- A 코드 패턴(AC-01) ----


@pytest.mark.parametrize(
    ("code", "key"),
    [
        ("a = [3, 1]\na = a.sort()\nprint(a)", "mutating-assign"),
        ("a = []\nb = a.append(1)", "mutating-assign"),
        ("x = 3\nif x == 1 or 2:\n    print(x)", "or-constant"),
        ('name = "a"\nif name == "a" or "b":\n    pass', "or-constant"),
        ('s = "abc"\ns.upper()\nprint(s)', "discarded-result"),
        ("a = [2, 1]\nsorted(a)\nprint(a)", "discarded-result"),
        ('def greet():\n    print("hi")\ngreet', "func-no-paren"),
        ('def greet():\n    print("hi")\n', "func-never-called"),
    ],
)
def test_코드_패턴이_잡힌다(code, key):
    assert key in keys(code)


@pytest.mark.parametrize(
    "code",
    [
        "a = [3, 1]\na.sort()\nprint(a)",
        "a = sorted([3, 1])",
        "x = 3\nif x == 1 or x == 2:\n    print(x)",
        "x = 3\nif x in (1, 2) or x > 5:\n    print(x)",
        'name = input() or "기본"',
        "ok = x == 1 or False",
        's = "abc"\ns = s.upper()\nprint(s.lower())',
        'print(", ".join(["a", "b"]))',
        'def greet():\n    print("hi")\ngreet()',
        "def double(n):\n    return n * 2\nprint(list(map(double, [1])))",
        "class Slime:\n    def hit(self):\n        pass\n",
    ],
)
def test_맞는_코드는_코드_패턴이_없다(code):
    assert keys(code) == []


def test_함수_테스트_스테이지는_부르지_않아도_된다():
    code = "def double(n):\n    return n * 2\n"
    assert "func-never-called" in keys(code)
    assert keys(code, has_function_check=True) == []


# ---- B 에러와 함께 ----


WHILE_STUCK = "i = 0\nwhile i < 3:\n    print(i)\n"


def test_while_조건이_안_바뀌면_시간_초과일_때만():
    assert keys(WHILE_STUCK, status="timeout") == ["while-no-update"]
    assert keys(WHILE_STUCK, status="ok") == []


@pytest.mark.parametrize(
    "code",
    [
        "i = 0\nwhile i < 3:\n    i += 1\n",
        "items = [1]\nwhile items:\n    items.pop()\n",
        "while not at_goal():\n    move()\n",
        "i = 0\nwhile i < 3:\n    if i:\n        break\n",
        "while True:\n    pass\n",
    ],
)
def test_while_조건을_바꿀_수_있으면_안_잡힌다(code):
    assert "while-no-update" not in keys(code, status="timeout")


def test_input_문자열():
    error = ExecError(
        type="TypeError", message='can only concatenate str (not "int") to str', line=2
    )
    code = "n = input()\nprint(n + 1)"
    found = detect(ast.parse(code), status="error", error=error)
    assert found == [Found("input-str", 2)]
    assert keys("n = '3'\nprint(n + 1)", status="error", error=error) == []
    other = ExecError(type="TypeError", message="f() takes 1 positional argument", line=2)
    assert keys(code, status="error", error=other) == []


def test_index_len():
    error = ExecError(type="IndexError", message="list index out of range", line=2)
    assert keys("a = [1]\nprint(a[len(a)])", status="error", error=error) == ["index-len"]
    code = "a = [1]\nfor i in range(len(a) + 1):\n    print(a[i])"
    assert keys(code, status="error", error=error) == ["index-len"]
    assert keys("a = [1]\nprint(a[5])", status="error", error=error) == []
    # 같은 코드라도 IndexError가 아니면 보지 않는다
    assert keys("a = [1]\nprint(a[len(a) - 1])", status="ok") == []


def test_비교에_대입():
    error = ExecError(
        type="SyntaxError",
        message="invalid syntax. Maybe you meant '==' or ':=' instead of '='?",
        line=2,
    )
    assert detect(None, status="error", error=error) == [Found("assign-compare", 2)]
    plain = ExecError(type="SyntaxError", message="invalid syntax", line=2)
    assert detect(None, status="error", error=plain) == []


# ---- C 판정 결과와 함께 ----

PRINT_ONLY = "def double(n):\n    print(n * 2)\n"


def test_print만_쓴_함수():
    check = function_check("double", case(4, None))
    found = detect(ast.parse(PRINT_ONLY), status="ok", error=None, checks=[check])
    assert Found("print-not-return", 1) in found
    # 실행(판정 없음)에는 C가 없다
    assert "print-not-return" not in keys(PRINT_ONLY, has_function_check=True)
    # 보이는 케이스가 없으면(숨은 케이스만 실패) 잡지 않는다
    hidden_only = function_check("double")
    assert "print-not-return" not in keys(PRINT_ONLY, checks=[hidden_only])
    # return이 있으면 잡지 않는다
    code = "def double(n):\n    print(n)\n    return n * 2\n"
    assert "print-not-return" not in keys(code, checks=[check])


def test_반복_첫_바퀴_return():
    code = (
        "def has_even(nums):\n    for n in nums:\n        if n % 2 == 0:\n"
        "            return True\n        else:\n            return False\n"
    )
    check = function_check("has_even")
    assert Found("early-return", 3) in detect(
        ast.parse(code), status="ok", error=None, checks=[check]
    )
    fixed = (
        "def has_even(nums):\n    for n in nums:\n        if n % 2 == 0:\n"
        "            return True\n    return False\n"
    )
    assert "early-return" not in keys(fixed, checks=[check])
    assert "early-return" not in keys(code, checks=[function_check("has_even", passed=True)])


def test_range_끝_값():
    code = "for i in range(1, 3):\n    print(i)\n"
    shown = PublicCheck(kind="output", passed=False, expected_output="1\n2\n3\n")
    assert keys(code, stdout="1\n2\n", checks=[shown]) == ["range-end"]
    # 비공개 기대 출력(expected_output None)이면 잡지 않는다
    private = PublicCheck(kind="output", passed=False)
    assert keys(code, stdout="1\n2\n", checks=[private]) == []
    # 줄 수 차이가 1이 아니면 잡지 않는다
    far = PublicCheck(kind="output", passed=False, expected_output="1\n2\n3\n4\n")
    assert keys(code, stdout="1\n2\n", checks=[far]) == []
    assert keys("print(1)\nprint(2)\n", stdout="1\n2\n", checks=[shown]) == []


def test_나누기_실수():
    code = "def half(n):\n    return n / 2\n"
    check = function_check("half", case(2, 2.0))
    assert "float-div" in keys(code, checks=[check], has_function_check=True)
    assert "float-div" not in keys(code, checks=[function_check("half", case(2, 2.5))])
    assert "float-div" not in keys(
        "def half(n):\n    return n // 2 + 0.0\n", checks=[check], has_function_check=True
    )


# ---- 설명 파일(AC-02) ----


def test_설명_파일_키가_알아보는_목록과_같다():
    assert set(GUIDES) == set(KEYS)


def test_설명이_빠지면_로더_오류(tmp_path):
    text = (REPO_ROOT / "content" / "misconceptions.yaml").read_text(encoding="utf-8")
    start = text.index("float-div:")
    end = text.index("discarded-result:")
    path = tmp_path / "misconceptions.yaml"
    path.write_text(text[:start] + text[end:], encoding="utf-8")
    with pytest.raises(ContentError, match="오개념 설명이 없다: float-div"):
        load_misconceptions(path)


def test_모르는_키와_빈_문구는_로더_오류(tmp_path):
    text = (REPO_ROOT / "content" / "misconceptions.yaml").read_text(encoding="utf-8")
    path = tmp_path / "misconceptions.yaml"
    path.write_text(text + "made-up:\n  title: t\n  explain: e\n  hint: h\n", encoding="utf-8")
    with pytest.raises(ContentError, match="알 수 없는 오개념 키: made-up"):
        load_misconceptions(path)
    path.write_text(text.replace("  hint: 이름 뒤에 괄호를 붙여 부른다.", '  hint: ""'), "utf-8")
    with pytest.raises(ContentError) as info:
        load_misconceptions(path)
    assert str(path) in info.value.messages[0]


def test_파일_순서대로_최대_2개():
    found = [Found("func-never-called", 1), Found("mutating-assign", 2), Found("assign-compare", 3)]
    shown = describe(GUIDES, found)
    order = list(GUIDES)
    assert len(shown) == MAX_SHOWN
    assert [s["key"] for s in shown] == sorted(
        ["func-never-called", "mutating-assign", "assign-compare"], key=order.index
    )[:MAX_SHOWN]
    assert set(shown[0]) == {"key", "title", "explain", "hint", "line"}


# ---- API(AC-03, 04) ----


def test_실행에_코드_패턴이_보인다(client):
    code = "a = [1]\na = a.sort()\nprint(a)"
    body = client.post("/api/stages/ch01-s01/runs", json={"code": code}).json()
    assert [m["key"] for m in body["misconceptions"]] == ["mutating-assign"]
    assert body["misconceptions"][0]["line"] == 2


def test_실패한_제출에_보이고_통과하면_없다(client, db_session):
    code = "def greet():\n    print(1)\n"
    failed = client.post("/api/stages/ch01-s01/submissions", json={"code": code}).json()
    assert failed["passed"] is False
    assert [m["key"] for m in failed["misconceptions"]] == ["func-never-called"]
    row = db_session.scalars(select(Submission).order_by(Submission.id.desc())).first()
    assert row.result["misconceptions"][0]["key"] == "func-never-called"

    # 통과한 제출은 오개념이 있어도 보이지 않는다(O1). 별·진행은 그대로다
    passing = "def greet():\n    pass\nprint(1)\n"
    ok = client.post("/api/stages/ch01-s01/submissions", json={"code": passing}).json()
    assert ok["passed"] is True and ok["stars"] == 3
    assert ok["misconceptions"] == []


def test_숨은_케이스만_실패하면_판정_결과_오개념이_없다(client):
    first = client.post("/api/stages/ch01-s01/submissions", json={"code": "print(1)"})
    assert first.json()["passed"] is True
    # 공개 케이스(2 → 4)는 맞고 숨은 케이스(31337)만 62674.0(실수)으로 틀린다.
    # 숨은 케이스 값으로 float-div를 잡으면 숨은 정보가 새는 것이다
    code = (
        "def double(n):\n    if n == 2:\n        return 4\n    return n * 4 / 2\n"
        "secret = 'SECRET_VALUE_42'\nprint('HIDDEN_OUTPUT_77')\n"
    )
    body = client.post("/api/stages/ch01-s02/submissions", json={"code": code}).json()
    assert body["passed"] is False
    assert body["misconceptions"] == []


def test_print만_쓴_함수는_제출에서_짚는다(client):
    assert client.post("/api/stages/ch01-s01/submissions", json={"code": "print(1)"}).json()[
        "passed"
    ]
    code = (
        "def double(n):\n    print(n * 2)\nsecret = 'SECRET_VALUE_42'\nprint('HIDDEN_OUTPUT_77')\n"
    )
    body = client.post("/api/stages/ch01-s02/submissions", json={"code": code}).json()
    assert body["passed"] is False
    assert [m["key"] for m in body["misconceptions"]] == ["print-not-return"]
    assert body["stars"] == 0


# ---- 콘텐츠 검사(AC-05) ----


def test_모범_답안의_코드_패턴은_콘텐츠_검사가_막는다():
    from conftest import make_stage

    from play.content.check import solution_misconceptions

    checks = [{"id": "out", "kind": "output", "expected": "None"}]
    bad = make_stage(checks, solution="a = [1]\na = a.sort()\nprint(a)\n")
    expected = "모범 답안에서 오개념 mutating-assign가 잡힌다(2번째 줄)"
    assert solution_misconceptions(bad) == [expected]
    good = make_stage(checks, solution="a = [1]\na.sort()\nprint(None)\n")
    assert solution_misconceptions(good) == []
