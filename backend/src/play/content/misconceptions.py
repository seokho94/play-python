"""오개념 설명 파일(M23, FR-LRN-09). 알아보는 코드는 judge/misconceptions.py다."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from play.content.loader import ContentError, format_validation_error
from play.judge.misconceptions import KEYS, Found

# 한 번에 보이는 최대 개수(정의서 4절)
MAX_SHOWN = 2


class MisconceptionGuide(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    explain: str = Field(min_length=1)
    hint: str = Field(min_length=1)


class _GuideFile(BaseModel):
    guides: dict[str, MisconceptionGuide]


def load_misconceptions(path: Path) -> dict[str, MisconceptionGuide]:
    """파일 순서를 지킨 딕셔너리. 순서가 화면 우선순위다."""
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
    problems = []
    missing = [key for key in KEYS if key not in guides]
    if missing:
        problems.append(f"{path}: 오개념 설명이 없다: {', '.join(missing)}")
    unknown = [key for key in guides if key not in KEYS]
    if unknown:
        problems.append(f"{path}: 알 수 없는 오개념 키: {', '.join(unknown)}")
    if problems:
        raise ContentError(problems)
    return guides


def describe(guides: dict[str, MisconceptionGuide], found: list[Found]) -> list[dict]:
    """잡힌 오개념을 파일 순서대로 최대 MAX_SHOWN개 문구로 바꾼다."""
    lines = {item.key: item.line for item in found}
    ordered = [key for key in guides if key in lines][:MAX_SHOWN]
    return [{"key": key, **guides[key].model_dump(), "line": lines[key]} for key in ordered]
