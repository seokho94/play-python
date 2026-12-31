"""오개념 알아보기(M23, FR-LRN-09·10). 문구는 content/misconceptions.yaml에 있다.

플레이어 코드는 ast로 읽기만 한다. 판정 결과는 화면에 보내는 공개용(보이는 케이스,
보여주는 기대 출력)만 받는다. 숨은 케이스·비공개 기대 출력·모범 답안은 받지 않는다.
"""

import ast
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from play.executor.base import ExecError

# 코드 패턴(A): 코드만 본다. 모범 답안에서 잡히면 콘텐츠 검사가 실패한다
CODE_KEYS = (
    "mutating-assign",
    "or-constant",
    "discarded-result",
    "func-no-paren",
    "func-never-called",
)
# 에러와 함께(B): 그 에러·상태로 끝났을 때만
ERROR_KEYS = ("while-no-update", "input-str", "index-len", "assign-compare")
# 판정 결과와 함께(C): 통과 못한 제출에서만
RESULT_KEYS = ("print-not-return", "early-return", "range-end", "float-div")
KEYS = CODE_KEYS + ERROR_KEYS + RESULT_KEYS

MUTATING_METHODS = {"sort", "append", "extend", "insert", "remove", "reverse", "clear"}
STRING_METHODS = {
    "upper",
    "lower",
    "strip",
    "lstrip",
    "rstrip",
    "replace",
    "title",
    "capitalize",
    "swapcase",
    "split",
    "join",
    "format",
}
ASSIGN_COMPARE_HINT = "Maybe you meant '=='"


@dataclass(frozen=True)
class Found:
    key: str
    line: int | None


@dataclass(frozen=True)
class PublicCase:
    """화면에 보이는 함수 테스트 케이스 하나."""

    expected: Any
    actual: Any
    passed: bool
    error: str | None


@dataclass(frozen=True)
class PublicCheck:
    """화면에 보내는 조건 결과에서 알아보기에 필요한 것만."""

    kind: str
    passed: bool
    function_name: str | None = None
    expected_output: str | None = None  # show_expected: true일 때만
    cases: tuple[PublicCase, ...] = ()


def _calls_named(tree: ast.AST, name: str) -> Iterator[ast.Call]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == name:
                yield node


def _top_functions(tree: ast.Module) -> dict[str, ast.FunctionDef]:
    return {s.name: s for s in tree.body if isinstance(s, ast.FunctionDef)}


def _function(tree: ast.Module, name: str | None) -> ast.FunctionDef | None:
    if name is None:
        return None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    return None


# ---- A 코드 패턴 ----


def _mutating_assign(tree: ast.Module) -> int | None:
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and isinstance(node.value, ast.Call):
            func = node.value.func
            if isinstance(func, ast.Attribute) and func.attr in MUTATING_METHODS:
                return node.lineno
    return None


def _or_constant(tree: ast.Module) -> int | None:
    for node in ast.walk(tree):
        if not (isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or)):
            continue
        has_compare = any(isinstance(v, ast.Compare) for v in node.values)
        constant = any(
            isinstance(v, ast.Constant) and v.value is not None and not isinstance(v.value, bool)
            for v in node.values[1:]
        )
        if has_compare and constant:
            return node.lineno
    return None


def _discarded_result(tree: ast.Module) -> int | None:
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            func = node.value.func
            if isinstance(func, ast.Attribute) and func.attr in STRING_METHODS:
                return node.lineno
            if isinstance(func, ast.Name) and func.id == "sorted":
                return node.lineno
    return None


def _func_no_paren(tree: ast.Module) -> int | None:
    defined = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Name):
            if node.value.id in defined:
                return node.lineno
    return None


def _func_never_called(tree: ast.Module) -> int | None:
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    for name, node in _top_functions(tree).items():
        if name not in used:
            return node.lineno
    return None


def code_patterns(tree: ast.Module, has_function_check: bool) -> list[Found]:
    """A 묶음. 콘텐츠 검사가 모범 답안에도 쓴다."""
    found: list[Found] = []
    checks = [
        ("mutating-assign", _mutating_assign),
        ("or-constant", _or_constant),
        ("discarded-result", _discarded_result),
        ("func-no-paren", _func_no_paren),
    ]
    for key, finder in checks:
        line = finder(tree)
        if line is not None:
            found.append(Found(key, line))
    # 함수 테스트 스테이지는 판정이 함수를 부른다
    if not has_function_check:
        line = _func_never_called(tree)
        if line is not None:
            found.append(Found("func-never-called", line))
    return found


# ---- B 에러와 함께 ----


def _assigned_names(nodes: list[ast.stmt]) -> set[str]:
    names: set[str] = set()
    for stmt in nodes:
        for node in ast.walk(stmt):
            targets: list[ast.AST] = []
            if isinstance(node, ast.Assign):
                targets = list(node.targets)
            elif isinstance(node, (ast.AugAssign, ast.AnnAssign, ast.For)):
                targets = [node.target]
            elif isinstance(node, ast.NamedExpr):
                targets = [node.target]
            for target in targets:
                names |= {n.id for n in ast.walk(target) if isinstance(n, ast.Name)}
    return names


def _while_no_update(tree: ast.Module) -> int | None:
    for node in ast.walk(tree):
        if not isinstance(node, ast.While):
            continue
        called = {
            c.func.id
            for c in ast.walk(node.test)
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)
        }
        names = {n.id for n in ast.walk(node.test) if isinstance(n, ast.Name)} - called
        if not names:
            continue
        body = [n for stmt in node.body for n in ast.walk(stmt)]
        if any(isinstance(n, (ast.Break, ast.Return)) for n in body):
            continue
        # 함수·메서드 호출(move(), pop())은 상태를 바꿀 수 있다. print만 허용한다
        calls = [n for n in body if isinstance(n, ast.Call)]
        if any(not (isinstance(c.func, ast.Name) and c.func.id == "print") for c in calls):
            continue
        if not names & _assigned_names(node.body):
            return node.lineno
    return None


def _index_len(tree: ast.Module) -> int | None:
    def is_len(node: ast.AST) -> bool:
        return (
            isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "len"
        )

    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript) and is_len(node.slice):
            return node.lineno
    for call in _calls_named(tree, "range"):
        for arg in call.args:
            if (
                isinstance(arg, ast.BinOp)
                and isinstance(arg.op, ast.Add)
                and (is_len(arg.left) or is_len(arg.right))
            ):
                return call.lineno
    return None


def _str_int_message(message: str) -> bool:
    return "str" in message and ("int" in message or "float" in message)


def error_patterns(tree: ast.Module | None, status: str, error: ExecError | None) -> list[Found]:
    found: list[Found] = []
    if status == "timeout" and tree is not None:
        line = _while_no_update(tree)
        if line is not None:
            found.append(Found("while-no-update", line))
    if error is None:
        return found
    if (
        error.type == "TypeError"
        and tree is not None
        and _str_int_message(error.message)
        and any(True for _ in _calls_named(tree, "input"))
    ):
        found.append(Found("input-str", error.line))
    if error.type == "IndexError" and tree is not None:
        line = _index_len(tree)
        if line is not None:
            found.append(Found("index-len", line))
    if error.type == "SyntaxError" and ASSIGN_COMPARE_HINT in error.message:
        found.append(Found("assign-compare", error.line))
    return found


# ---- C 판정 결과와 함께 ----


def _returns_value(func: ast.FunctionDef) -> bool:
    return any(isinstance(n, ast.Return) and n.value is not None for n in ast.walk(func))


def _print_not_return(tree: ast.Module, check: PublicCheck) -> int | None:
    returned_none = any(
        not c.passed and c.error is None and c.actual is None and c.expected is not None
        for c in check.cases
    )
    func = _function(tree, check.function_name)
    if not returned_none or func is None:
        return None
    if any(True for _ in _calls_named(func, "print")) and not _returns_value(func):
        return func.lineno
    return None


def _early_return(tree: ast.Module, check: PublicCheck) -> int | None:
    func = _function(tree, check.function_name)
    if func is None:
        return None
    for node in ast.walk(func):
        if not (isinstance(node, ast.For) and node.body):
            continue
        last = node.body[-1]
        if (
            isinstance(last, ast.If)
            and any(isinstance(s, ast.Return) for s in last.body)
            and any(isinstance(s, ast.Return) for s in last.orelse)
        ):
            return last.lineno
    return None


def _lines(text: str) -> list[str]:
    stripped = "\n".join(line.rstrip() for line in text.replace("\r\n", "\n").split("\n"))
    stripped = stripped.strip("\n")
    return stripped.split("\n") if stripped else []


def _range_end(tree: ast.Module, check: PublicCheck, stdout: str) -> int | None:
    if check.expected_output is None:
        return None
    calls = list(_calls_named(tree, "range"))
    if not calls:
        return None
    if abs(len(_lines(stdout)) - len(_lines(check.expected_output))) == 1:
        return calls[0].lineno
    return None


def _float_div(tree: ast.Module, check: PublicCheck) -> int | None:
    divisions = [
        n for n in ast.walk(tree) if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div)
    ]
    if not divisions:
        return None
    for case in check.cases:
        expected, actual = case.expected, case.actual
        if (
            not case.passed
            and isinstance(expected, int)
            and not isinstance(expected, bool)
            and isinstance(actual, float)
            and actual == expected
        ):
            return divisions[0].lineno
    return None


def result_patterns(tree: ast.Module, checks: list[PublicCheck], stdout: str) -> list[Found]:
    found: list[Found] = []
    for check in checks:
        if check.passed:
            continue
        line: int | None = None
        if check.kind == "function":
            line = _print_not_return(tree, check)
            if line is not None:
                found.append(Found("print-not-return", line))
            line = _early_return(tree, check)
            if line is not None:
                found.append(Found("early-return", line))
            line = _float_div(tree, check)
            if line is not None:
                found.append(Found("float-div", line))
        elif check.kind == "output":
            line = _range_end(tree, check, stdout)
            if line is not None:
                found.append(Found("range-end", line))
    return found


def detect(
    tree: ast.Module | None,
    *,
    status: str,
    error: ExecError | None = None,
    stdout: str = "",
    has_function_check: bool = False,
    checks: list[PublicCheck] | None = None,
) -> list[Found]:
    """잡힌 오개념 전부(키마다 처음 하나). checks가 None이면 실행(판정 없음)이다."""
    found: list[Found] = []
    if tree is not None:
        found += code_patterns(tree, has_function_check)
    found += error_patterns(tree, status, error)
    if tree is not None and checks is not None:
        found += result_patterns(tree, checks, stdout)
    seen: set[str] = set()
    unique: list[Found] = []
    for item in found:
        if item.key not in seen:
            seen.add(item.key)
            unique.append(item)
    return unique
