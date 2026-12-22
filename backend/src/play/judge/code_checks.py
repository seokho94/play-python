"""코드 조건 판정(FR-JDG-05). 구문 트리만 보므로 주석·문자열 안의 단어에 속지 않는다."""

import ast

from play.content.schema import CodeCheck

_NODE_TYPES: dict[str, tuple[type[ast.AST], ...]] = {
    "for": (ast.For, ast.AsyncFor),
    "while": (ast.While,),
    "if": (ast.If,),
    "def": (ast.FunctionDef, ast.AsyncFunctionDef),
    "return": (ast.Return,),
    "fstring": (ast.JoinedStr,),
    "list_comp": (ast.ListComp,),
    "try": (ast.Try, ast.TryStar),
    "class": (ast.ClassDef,),
    "import": (ast.Import, ast.ImportFrom),
}


def _has(tree: ast.Module, name: str) -> bool:
    if name.startswith("call:"):
        target = name.removeprefix("call:")
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Name) and func.id == target:
                    return True
                if isinstance(func, ast.Attribute) and func.attr == target:
                    return True
        return False
    types = _NODE_TYPES[name]
    return any(isinstance(node, types) for node in ast.walk(tree))


def count_lines(code: str) -> int:
    """빈 줄과 주석만 있는 줄을 뺀 줄 수."""
    count = 0
    for line in code.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            count += 1
    return count


def evaluate(check: CodeCheck, tree: ast.Module, code: str) -> tuple[bool, str]:
    missing = [name for name in check.require if not _has(tree, name)]
    if missing:
        return False, f"필수 문법이 없다: {', '.join(missing)}"
    used = [name for name in check.forbid if _has(tree, name)]
    if used:
        return False, f"쓰면 안 되는 문법을 썼다: {', '.join(used)}"
    if check.max_lines is not None:
        lines = count_lines(code)
        if lines > check.max_lines:
            return False, f"코드가 {lines}줄이다(최대 {check.max_lines}줄)"
    return True, _describe(check)


def _describe(check: CodeCheck) -> str:
    parts = []
    if check.require:
        parts.append(f"필수: {', '.join(check.require)}")
    if check.forbid:
        parts.append(f"금지: {', '.join(check.forbid)}")
    if check.max_lines is not None:
        parts.append(f"{check.max_lines}줄 이내")
    return " / ".join(parts)
