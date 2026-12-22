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


class Chapter(_Strict):
    title: str
    intro: str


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


Check = Annotated[
    OutputCheck | FunctionCheck | VariableCheck | CodeCheck,
    Field(discriminator="kind"),
]


class Stage(_Strict):
    type: Literal["quiz", "grid"]
    title: str
    goal: str
    concept: str
    starter_code: str
    stdin: str = ""
    seed: int = 0
    checks: list[Check] = Field(min_length=1)
    hints: list[str] = Field(min_length=1, max_length=3)
    solution: str
    grid: dict[str, Any] | None = None

    @model_validator(mode="after")
    def _rules(self) -> Stage:
        if self.type == "grid":
            raise ValueError("grid 유형은 M3에서 지원한다")
        ids = [check.id for check in self.checks]
        duplicated = sorted({i for i in ids if ids.count(i) > 1})
        if duplicated:
            raise ValueError(f"Check id가 중복되었다: {', '.join(duplicated)}")
        if all(check.bonus for check in self.checks):
            raise ValueError("보너스가 아닌 Check가 1개 이상 있어야 한다")
        return self
