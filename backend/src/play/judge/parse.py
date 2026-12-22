"""실행 전 구문 검사(FR-JDG-09). 코드를 실행하지 않는다."""

import ast
from dataclasses import dataclass

from play.executor.base import ExecError

PLAYER_FILE = "<player>"


@dataclass
class ParseResult:
    tree: ast.Module | None
    error: ExecError | None


def parse_code(code: str) -> ParseResult:
    try:
        tree = ast.parse(code, PLAYER_FILE)
        # 'return' outside function 같은 오류는 ast.parse를 통과하고 컴파일 단계에서 걸린다
        compile(tree, PLAYER_FILE, "exec")
    except SyntaxError as exc:  # IndentationError 포함
        return ParseResult(
            None, ExecError(type=type(exc).__name__, message=exc.msg, line=exc.lineno)
        )
    except (RecursionError, MemoryError, ValueError) as exc:
        return ParseResult(None, ExecError(type=type(exc).__name__, message=str(exc), line=None))
    return ParseResult(tree, None)
