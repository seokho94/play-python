"""content/ 폴더의 YAML 파일을 읽어 스키마로 검증한다."""

from dataclasses import dataclass, field
from pathlib import Path

import yaml
from pydantic import ValidationError

from play.content.schema import Chapter, Stage

# Pydantic 오류 종류 → 한국어
_ERROR_TEXT = {
    "missing": "필수 필드",
    "extra_forbidden": "정의되지 않은 필드",
    "string_type": "문자열이어야 한다",
    "int_type": "정수여야 한다",
    "int_parsing": "정수여야 한다",
    "bool_type": "true 또는 false여야 한다",
    "bool_parsing": "true 또는 false여야 한다",
    "list_type": "리스트여야 한다",
    "dict_type": "딕셔너리여야 한다",
    "too_short": "항목이 부족하다",
    "too_long": "항목이 너무 많다",
    "string_too_short": "비어 있으면 안 된다",
    "string_pattern_mismatch": "이름 형식이 맞지 않다",
    "greater_than_equal": "값이 너무 작다",
    "less_than_equal": "값이 너무 크다",
    "literal_error": "허용되지 않는 값",
    "union_tag_invalid": "kind 값이 output, function, variable, code, game 중 하나가 아니다",
    "union_tag_not_found": "kind 필드가 없다",
}


_CHECK_KINDS = {"output", "function", "variable", "code", "game"}


class ContentError(Exception):
    """스테이지·챕터 파일 오류. 메시지마다 파일 경로를 담는다."""

    def __init__(self, messages: list[str]):
        super().__init__("\n".join(messages))
        self.messages = messages


@dataclass
class LoadedStage:
    id: str
    path: Path
    stage: Stage


@dataclass
class LoadedChapter:
    id: str
    path: Path
    chapter: Chapter
    stages: list[LoadedStage] = field(default_factory=list)


def format_validation_error(path: Path, exc: ValidationError) -> list[str]:
    messages = []
    for err in exc.errors():
        parts = list(err["loc"])
        # 구분 필드(kind) 값이 경로에 끼어든다: checks.0.output.expected → checks.0.expected
        parts = [
            p
            for i, p in enumerate(parts)
            if not (p in _CHECK_KINDS and i > 0 and isinstance(parts[i - 1], int))
        ]
        loc = ".".join(str(part) for part in parts)
        if err["type"] == "value_error":
            text = str(err.get("ctx", {}).get("error", err["msg"]))
        else:
            text = _ERROR_TEXT.get(err["type"], err["msg"])
        messages.append(f"{path}: {loc}: {text}" if loc else f"{path}: {text}")
    return messages


def stage_id_for(path: Path) -> str:
    """content/chapters/ch01/s01.yaml → ch01-s01. 그 밖의 위치는 파일 이름."""
    if path.parent.parent.name == "chapters":
        return f"{path.parent.name}-{path.stem}"
    return path.stem


def _read_yaml(path: Path) -> object:
    try:
        with path.open(encoding="utf-8") as f:
            return yaml.safe_load(f)
    except OSError as exc:
        raise ContentError([f"{path}: 파일을 읽을 수 없다({exc.strerror})"]) from exc
    except yaml.YAMLError as exc:
        raise ContentError([f"{path}: YAML 형식 오류: {exc}"]) from exc


def load_stage_file(path: Path) -> LoadedStage:
    data = _read_yaml(path)
    if not isinstance(data, dict):
        raise ContentError([f"{path}: 최상위가 딕셔너리여야 한다"])
    try:
        stage = Stage.model_validate(data)
    except ValidationError as exc:
        raise ContentError(format_validation_error(path, exc)) from exc
    return LoadedStage(id=stage_id_for(path), path=path, stage=stage)


def load_chapter_file(path: Path) -> Chapter:
    data = _read_yaml(path)
    if not isinstance(data, dict):
        raise ContentError([f"{path}: 최상위가 딕셔너리여야 한다"])
    try:
        return Chapter.model_validate(data)
    except ValidationError as exc:
        raise ContentError(format_validation_error(path, exc)) from exc


def load_content(content_dir: Path) -> list[LoadedChapter]:
    """모든 챕터와 스테이지를 읽는다. 오류는 모아서 한 번에 던진다."""
    chapters_dir = content_dir / "chapters"
    if not chapters_dir.is_dir():
        raise ContentError([f"{chapters_dir}: 폴더가 없다"])
    chapters: list[LoadedChapter] = []
    errors: list[str] = []
    for chapter_dir in sorted(p for p in chapters_dir.iterdir() if p.is_dir()):
        chapter_path = chapter_dir / "chapter.yaml"
        chapter = None
        try:
            chapter = load_chapter_file(chapter_path)
        except ContentError as exc:
            errors.extend(exc.messages)
        stages = []
        for stage_path in sorted(chapter_dir.glob("*.yaml")):
            if stage_path.name == "chapter.yaml":
                continue
            try:
                stages.append(load_stage_file(stage_path))
            except ContentError as exc:
                errors.extend(exc.messages)
        if chapter is not None:
            chapters.append(LoadedChapter(chapter_dir.name, chapter_path, chapter, stages))
    if errors:
        raise ContentError(errors)
    return chapters
