"""챕터·스테이지 스키마(02 문서 3·4절). AI 구조화 출력(M4)도 이 모델의 JSON 스키마를 쓴다."""

import re
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# 02 문서 4.2절 코드 조건 이름
CODE_CHECK_NAMES = {
    "for",
    "while",
    "if",
    "def",
    "return",
    "fstring",
    "list_comp",
    "try",
    "class",
    "import",
}
CALL_PATTERN = re.compile(r"^call:[A-Za-z_][A-Za-z0-9_]*$")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


LESSON_MIN_TOPICS = 3
LESSON_MAX_TOPICS = 5
LESSON_EXAMPLE_MAX_LINES = 15


class LessonSection(_Strict):
    """수업 화면 주제 하나(M21, FR-LRN-07): 설명과 실행해 볼 수 있는 예제."""

    title: str = Field(min_length=1)
    body: str = Field(min_length=1)
    example: str | None = None

    @field_validator("title", "body")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("비어 있으면 안 된다")
        return value

    @field_validator("example")
    @classmethod
    def _short_example(cls, value: str | None) -> str | None:
        if value is not None and len(value.rstrip("\n").split("\n")) > LESSON_EXAMPLE_MAX_LINES:
            raise ValueError(f"수업 예제는 {LESSON_EXAMPLE_MAX_LINES}줄 이하여야 한다")
        return value


class Chapter(_Strict):
    title: str
    intro: str
    # 수업 화면(M21). 없으면 수업 화면이 없다
    lesson: list[LessonSection] | None = Field(
        default=None, min_length=LESSON_MIN_TOPICS, max_length=LESSON_MAX_TOPICS
    )


class Floor(_Strict):
    """던전 층(M15, 02 문서 2.1절). 권장 진도는 표시만 하고 잠그지 않는다."""

    title: str
    intro: str
    recommended_chapter: int = Field(ge=1, le=12)
    boss: str = Field(pattern=r"^r\d{2}$")


class _CheckBase(_Strict):
    id: str = Field(min_length=1)
    bonus: bool = False


class OutputCheck(_CheckBase):
    kind: Literal["output"]
    expected: str
    show_expected: bool = True


class Case(_Strict):
    args: list[Any] = Field(default_factory=list)
    kwargs: dict[str, Any] = Field(default_factory=dict)
    expected: Any
    hidden: bool = False
    abs_tol: float | None = Field(default=None, ge=0)
    # 큰 입력 생성기(M17): make(rng)가 인자 목록을 돌려준다. 플레이어 프로세스 안에서 돈다
    generate: str | None = None
    seed: int = 0

    @model_validator(mode="after")
    def _generated(self) -> Case:
        if self.generate is not None:
            if self.args or self.kwargs:
                raise ValueError("generate 케이스에는 args·kwargs를 쓰지 않는다")
            if not self.hidden:
                raise ValueError("generate 케이스는 hidden: true여야 한다")
            if "def make" not in self.generate:
                raise ValueError("generate에는 make(rng) 함수가 있어야 한다")
        return self


class FunctionCheck(_CheckBase):
    kind: Literal["function"]
    name: str = Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")
    cases: list[Case] = Field(min_length=1)


class VariableCheck(_CheckBase):
    kind: Literal["variable"]
    name: str = Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")
    expected: Any


class CodeCheck(_CheckBase):
    kind: Literal["code"]
    require: list[str] = Field(default_factory=list)
    forbid: list[str] = Field(default_factory=list)
    max_lines: int | None = Field(default=None, ge=1)

    @field_validator("require", "forbid")
    @classmethod
    def _known_names(cls, names: list[str]) -> list[str]:
        for name in names:
            if name not in CODE_CHECK_NAMES and not CALL_PATTERN.match(name):
                raise ValueError(f"알 수 없는 코드 조건 이름: {name}")
        return names

    @model_validator(mode="after")
    def _not_empty(self) -> CodeCheck:
        if not self.require and not self.forbid and self.max_lines is None:
            raise ValueError("require, forbid, max_lines 중 하나는 있어야 한다")
        return self


class GameCheck(_CheckBase):
    kind: Literal["game"]
    goal: Literal["reach_exit", "collect_all", "defeat_all"]


BLANK = "___"


class BlankCheck(_CheckBase):
    """빈칸 스테이지(M20): 시작 코드의 `___` 자리만 채운다."""

    kind: Literal["blank"]

    @model_validator(mode="after")
    def _not_bonus(self) -> BlankCheck:
        # 빈칸 밖을 바꾼 풀이가 통과하면 안 된다
        if self.bonus:
            raise ValueError("blank 조건은 보너스로 쓸 수 없다")
        return self


class ChangeCheck(_CheckBase):
    """고치기 스테이지(M20): 시작 코드에서 바꾼 줄 수 상한."""

    kind: Literal["change"]
    max_lines: int = Field(ge=1)


Check = Annotated[
    OutputCheck | FunctionCheck | VariableCheck | CodeCheck | GameCheck | BlankCheck | ChangeCheck,
    Field(discriminator="kind"),
]

# 실행 결과를 보는 조건. blank·change·code만으로는 무엇을 채워도 통과하게 된다
RESULT_CHECKS = (OutputCheck, FunctionCheck, VariableCheck, GameCheck)

PREDICT_MIN_CHOICES = 2
PREDICT_MAX_CHOICES = 4


def _normalized(text: str) -> list[str]:
    """출력 비교(FR-JDG-01)와 같은 정규화. judge.compare를 부르면 순환 가져오기가 된다."""
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return lines


MAP_CHARS = set("#.SECM")
GOAL_TILE = {
    "reach_exit": ("E", "출구(E)"),
    "collect_all": ("C", "동전(C)"),
    "defeat_all": ("M", "몬스터(M)"),
}


def check_map(value: str) -> str:
    """맵 문자열 규칙: 같은 줄 길이, 2×2~20×20, 허용 글자, 시작 위치 1개."""
    rows = value.rstrip("\n").split("\n")
    widths = {len(row) for row in rows}
    if len(widths) != 1:
        raise ValueError("맵의 모든 줄 길이가 같아야 한다")
    width = widths.pop()
    if not (2 <= width <= 20 and 2 <= len(rows) <= 20):
        raise ValueError("맵 크기는 2×2 이상 20×20 이하여야 한다")
    bad = sorted({ch for row in rows for ch in row} - MAP_CHARS)
    if bad:
        raise ValueError(f"맵에 쓸 수 없는 글자가 있다: {' '.join(repr(c) for c in bad)}")
    starts = sum(row.count("S") for row in rows)
    if starts != 1:
        raise ValueError(f"시작 위치(S)는 정확히 1개여야 한다(현재 {starts}개)")
    return value


MAX_HIDDEN_MAPS = 3


class Grid(_Strict):
    """캐릭터 조작형 맵(02 문서 6절, M3 정의서 4.1절). 숨은 맵은 M16."""

    map: str
    dir: Literal["N", "E", "S", "W"]
    max_actions: int = Field(ge=1, le=500)
    # 같은 코드로 통과해야 하는 숨은 맵(M16). 화면·실행기 작업에 보내지 않는다
    hidden_maps: list[str] = Field(default_factory=list, max_length=MAX_HIDDEN_MAPS)

    @field_validator("map")
    @classmethod
    def _valid_map(cls, value: str) -> str:
        return check_map(value)

    @field_validator("hidden_maps")
    @classmethod
    def _valid_hidden(cls, value: list[str]) -> list[str]:
        for i, text in enumerate(value):
            try:
                check_map(text)
            except ValueError as exc:
                raise ValueError(f"숨은 맵 {i + 1}: {exc}") from exc
        return value

    def public(self) -> dict[str, Any]:
        """실행기 작업·화면에 보내는 공개 맵. 숨은 맵은 넣지 않는다."""
        return self.single(self.map)

    def single(self, map_text: str) -> dict[str, Any]:
        return {"map": map_text, "dir": self.dir, "max_actions": self.max_actions}


class Stage(_Strict):
    type: Literal["quiz", "grid", "predict"]
    title: str
    goal: str
    concept: str
    starter_code: str
    stdin: str = ""
    seed: int = 0
    # 예측 스테이지(M20)는 checks·solution을 쓰지 않는다. 다른 유형은 _rules가 요구한다
    checks: list[Check] = Field(default_factory=list)
    hints: list[str] = Field(min_length=1, max_length=3)
    solution: str = ""
    grid: Grid | None = None
    # 예측 스테이지(M20): 출력 선택지, 정답 번호, 맞힌 뒤 설명. answer·explain은 화면에 안 보낸다
    choices: list[str] | None = None
    answer: int | None = None
    explain: str | None = None
    # 효율 문제(M17): 스테이지 시간 제한(없으면 서버 설정), 통과하면 안 되는 느린 풀이
    time_limit_sec: float | None = Field(default=None, gt=0, le=5)
    slow_solution: str | None = None

    @property
    def large_cases(self) -> int:
        return sum(
            1
            for check in self.checks
            if isinstance(check, FunctionCheck)
            for case in check.cases
            if case.generate is not None
        )

    @property
    def is_efficiency(self) -> bool:
        return bool(self.large_cases or self.time_limit_sec or self.slow_solution)

    @property
    def is_predict(self) -> bool:
        return self.type == "predict"

    @property
    def function_names(self) -> dict[str, str]:
        """함수 테스트 조건 ID → 함수 이름(공개 정보, 화면 호출 표시에도 쓴다)."""
        return {c.id: c.name for c in self.checks if isinstance(c, FunctionCheck)}

    @property
    def has_function_check(self) -> bool:
        return bool(self.function_names)

    def _predict_rules(self) -> None:
        # 필드 존재가 아니라 값으로 본다. DB에는 기본값까지 담은 model_dump가 저장된다
        used = [
            name
            for name, value in (
                ("checks", self.checks),
                ("solution", self.solution),
                ("grid", self.grid),
                ("time_limit_sec", self.time_limit_sec),
                ("slow_solution", self.slow_solution),
            )
            if value
        ]
        if used:
            raise ValueError(f"predict 유형에는 {', '.join(used)} 필드를 쓰지 않는다")
        if not self.starter_code.strip():
            raise ValueError("predict 유형은 starter_code(읽을 코드)가 있어야 한다")
        choices = self.choices or []
        if not PREDICT_MIN_CHOICES <= len(choices) <= PREDICT_MAX_CHOICES:
            raise ValueError(
                f"predict 유형은 choices가 {PREDICT_MIN_CHOICES}~{PREDICT_MAX_CHOICES}개여야 한다"
                f"(현재 {len(choices)}개)"
            )
        if self.answer is None or not 0 <= self.answer < len(choices):
            raise ValueError(f"answer는 0 이상 {len(choices) - 1} 이하여야 한다")
        if not (self.explain or "").strip():
            raise ValueError("predict 유형은 explain(맞힌 뒤 설명)이 있어야 한다")
        seen: dict[tuple[str, ...], int] = {}
        for i, choice in enumerate(choices):
            key = tuple(_normalized(choice))
            if key in seen:
                raise ValueError(f"choices {seen[key]}번과 {i}번이 같은 출력이다")
            seen[key] = i

    @model_validator(mode="after")
    def _rules(self) -> Stage:
        if self.is_predict:
            self._predict_rules()
            return self
        for name in ("choices", "answer", "explain"):
            if getattr(self, name) is not None:
                raise ValueError(f"{name} 필드는 predict 유형에서만 쓴다")
        if not self.checks:
            raise ValueError("checks: 판정 조건이 1개 이상 있어야 한다")
        if "solution" not in self.model_fields_set:
            raise ValueError("solution: 필수 필드")
        if any(isinstance(c, BlankCheck) for c in self.checks):
            if BLANK not in self.starter_code:
                raise ValueError(f"blank 조건이 있으면 starter_code에 빈칸({BLANK})이 있어야 한다")
            if not any(isinstance(c, RESULT_CHECKS) and not c.bonus for c in self.checks):
                raise ValueError(
                    "blank 조건은 실행 결과를 보는 조건(output·function·variable·game)과 함께 쓴다"
                )
        game_checks = [c for c in self.checks if isinstance(c, GameCheck)]
        if self.type == "grid":
            if self.grid is None:
                raise ValueError("grid 유형은 grid 필드가 있어야 한다")
            if not any(not c.bonus for c in game_checks):
                raise ValueError("grid 유형은 보너스가 아닌 game Check가 1개 이상 있어야 한다")
            for check in game_checks:
                tile, label = GOAL_TILE[check.goal]
                if tile not in self.grid.map:
                    raise ValueError(f"{check.goal} 목표에는 맵에 {label}가 1개 이상 있어야 한다")
                for i, hidden in enumerate(self.grid.hidden_maps):
                    if tile not in hidden:
                        raise ValueError(
                            f"{check.goal} 목표에는 숨은 맵 {i + 1}에도 "
                            f"{label}가 1개 이상 있어야 한다"
                        )
        else:
            if self.grid is not None:
                raise ValueError("quiz 유형에는 grid 필드를 쓰지 않는다")
            if game_checks:
                raise ValueError("game Check는 grid 유형에서만 쓴다")
        ids = [check.id for check in self.checks]
        duplicated = sorted({i for i in ids if ids.count(i) > 1})
        if duplicated:
            raise ValueError(f"Check id가 중복되었다: {', '.join(duplicated)}")
        if all(check.bonus for check in self.checks):
            raise ValueError("보너스가 아닌 Check가 1개 이상 있어야 한다")
        return self
