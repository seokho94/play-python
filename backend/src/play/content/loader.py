"""content/ 폴더의 YAML 파일을 읽어 스키마로 검증한다."""

from dataclasses import dataclass, field
from pathlib import Path

import yaml
from pydantic import ValidationError

from play.areas import Area
from play.content.schema import Chapter, Floor, FunctionCheck, Stage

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
    "union_tag_invalid": (
        "kind 값이 output, function, variable, code, game, blank, change 중 하나가 아니다"
    ),
    "union_tag_not_found": "kind 필드가 없다",
}


_CHECK_KINDS = {"output", "function", "variable", "code", "game", "blank", "change"}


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
    """학교 챕터 또는 던전 층(area=dungeon). 던전 층이면 chapter는 Floor다."""

    id: str
    path: Path
    chapter: Chapter | Floor
    stages: list[LoadedStage] = field(default_factory=list)
    area: str = Area.SCHOOL


DUNGEON_MIN_HIDDEN = 3
# 콘텐츠 폴더 이름(영역 값과 별개다)
CHAPTERS_DIR = "chapters"
DUNGEON_DIR = "dungeon"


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
    """content/chapters/ch01/s01.yaml → ch01-s01, content/dungeon/dg01/r01.yaml → dg01-r01."""
    if path.parent.parent.name in (CHAPTERS_DIR, DUNGEON_DIR):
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


def load_chapter_file(path: Path, model: type[Chapter] | type[Floor] = Chapter) -> Chapter | Floor:
    data = _read_yaml(path)
    if not isinstance(data, dict):
        raise ContentError([f"{path}: 최상위가 딕셔너리여야 한다"])
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise ContentError(format_validation_error(path, exc)) from exc


def dungeon_room_errors(loaded: LoadedStage) -> list[str]:
    """던전 방 작성 규칙(FR-DGN-09): 힌트 1개, 보너스 없음, 함수 테스트 숨은 케이스 3개 이상."""
    stage, path = loaded.stage, loaded.path
    errors = []
    if stage.is_predict:
        # 던전은 코딩 문제 공간이라 예측 유형을 쓰지 않는다(M20)
        errors.append(f"{path}: type: 던전 방에는 predict 유형을 쓰지 않는다")
    if (stage.large_cases or stage.time_limit_sec) and stage.slow_solution is None:
        errors.append(f"{path}: slow_solution: 던전 효율 문제 방은 느린 풀이가 있어야 한다")
    if stage.grid is not None and not stage.grid.hidden_maps:
        errors.append(f"{path}: grid.hidden_maps: 던전 캐릭터 방은 숨은 맵이 1장 이상 있어야 한다")
    if len(stage.hints) != 1:
        count = len(stage.hints)
        errors.append(f"{path}: hints: 던전 방은 힌트가 정확히 1개여야 한다(현재 {count}개)")
    for check in stage.checks:
        if check.bonus:
            errors.append(f"{path}: checks.{check.id}: 던전 방에는 보너스 조건을 쓰지 않는다")
        if isinstance(check, FunctionCheck):
            hidden = sum(1 for case in check.cases if case.hidden)
            if hidden < DUNGEON_MIN_HIDDEN:
                errors.append(
                    f"{path}: checks.{check.id}: 던전 함수 테스트는 숨은 케이스가 "
                    f"{DUNGEON_MIN_HIDDEN}개 이상이어야 한다(현재 {hidden}개)"
                )
    return errors


def _load_folder(
    folder: Path, head_name: str, model: type[Chapter] | type[Floor], area: str, errors: list[str]
) -> LoadedChapter | None:
    head_path = folder / head_name
    head = None
    try:
        head = load_chapter_file(head_path, model)
    except ContentError as exc:
        errors.extend(exc.messages)
    stages = []
    for stage_path in sorted(folder.glob("*.yaml")):
        if stage_path.name == head_name:
            continue
        try:
            stages.append(load_stage_file(stage_path))
        except ContentError as exc:
            errors.extend(exc.messages)
    if head is None:
        return None
    if area == Area.DUNGEON:
        assert isinstance(head, Floor)
        if not (folder / f"{head.boss}.yaml").is_file():
            errors.append(f"{head_path}: boss: 보스 방 파일 {head.boss}.yaml이 없다")
        for loaded in stages:
            errors.extend(dungeon_room_errors(loaded))
    return LoadedChapter(folder.name, head_path, head, stages, area)


def load_content(content_dir: Path) -> list[LoadedChapter]:
    """학교 챕터 뒤에 던전 층(있으면)을 읽는다. 오류는 모아서 한 번에 던진다."""
    chapters_dir = content_dir / CHAPTERS_DIR
    if not chapters_dir.is_dir():
        raise ContentError([f"{chapters_dir}: 폴더가 없다"])
    chapters: list[LoadedChapter] = []
    errors: list[str] = []
    for chapter_dir in sorted(p for p in chapters_dir.iterdir() if p.is_dir()):
        loaded = _load_folder(chapter_dir, "chapter.yaml", Chapter, Area.SCHOOL, errors)
        if loaded is not None:
            chapters.append(loaded)
    dungeon_dir = content_dir / DUNGEON_DIR
    if dungeon_dir.is_dir():
        for floor_dir in sorted(p for p in dungeon_dir.iterdir() if p.is_dir()):
            loaded = _load_folder(floor_dir, "floor.yaml", Floor, Area.DUNGEON, errors)
            if loaded is not None:
                chapters.append(loaded)
    if errors:
        raise ContentError(errors)
    return chapters
