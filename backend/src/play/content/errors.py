"""에러 해설(FR-STG-04, M2 정의서 5.3절)."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from play.content.loader import ContentError, format_validation_error
from play.executor.base import ExecError

REQUIRED_KEYS = (
    "SyntaxError",
    "IndentationError",
    "NameError",
    "TypeError",
    "ValueError",
    "IndexError",
    "KeyError",
    "ZeroDivisionError",
    "AttributeError",
    "UnboundLocalError",
    "RecursionError",
    "ModuleNotFoundError",
    "EOFError",
    "AbnormalExit",
    "CodeTooLarge",
    "Timeout",
    "MemoryLimit",
    "ExecutorError",
    "_default",
)

# 실행 상태마다 붙일 해설 키(M19). 에러 탭 문구의 출처는 errors.yaml 하나다
STATUS_GUIDE_KEY = {
    "timeout": "Timeout",
    "memory": "MemoryLimit",
    "internal": "ExecutorError",
}


class ErrorGuide(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    explain: str = Field(min_length=1)
    hint: str = Field(min_length=1)


class _GuideFile(BaseModel):
    guides: dict[str, ErrorGuide]


def load_error_guides(path: Path) -> dict[str, ErrorGuide]:
    try:
        with path.open(encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except OSError as exc:
        raise ContentError([f"{path}: 파일을 읽을 수 없다({exc.strerror})"]) from exc
    except yaml.YAMLError as exc:
        raise ContentError([f"{path}: YAML 형식 오류: {exc}"]) from exc
    if not isinstance(data, dict):
        raise ContentError([f"{path}: 최상위가 딕셔너리여야 한다"])
    try:
        guides = _GuideFile.model_validate({"guides": data}).guides
    except ValidationError as exc:
        messages = [m.replace(": guides.", ": ", 1) for m in format_validation_error(path, exc)]
        raise ContentError(messages) from exc
    missing = [key for key in REQUIRED_KEYS if key not in guides]
    if missing:
        raise ContentError([f"{path}: 필수 해설이 없다: {', '.join(missing)}"])
    return guides


def find_guide(
    guides: dict[str, ErrorGuide], passed: bool, status: str, error: ExecError | None
) -> dict | None:
    """판정 결과에 맞는 해설. 통과했거나 에러 없는 실패면 None."""
    if passed:
        return None
    if status in STATUS_GUIDE_KEY:
        key = STATUS_GUIDE_KEY[status]
    elif error is not None:
        key = error.type if error.type in guides else "_default"
    else:
        return None
    guide = guides[key]
    return {"key": key, **guide.model_dump()}
