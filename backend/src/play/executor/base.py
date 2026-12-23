"""실행기 인터페이스와 입출력 모델(02 문서 7.1·7.2절)."""

from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

ExecStatus = Literal["ok", "error", "timeout", "memory", "internal"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ExecLimits(_Strict):
    time_sec: float
    memory_mb: int
    stdout_bytes: int
    stderr_bytes: int


class ExecCall(_Strict):
    id: str
    name: str
    args: list[Any] = Field(default_factory=list)
    kwargs: dict[str, Any] = Field(default_factory=dict)
    # M17: 러너가 이 생성기로 인자를 만든다(기대값은 여전히 담지 않는다)
    generate: str | None = None
    gen_seed: int = 0


class ExecJob(_Strict):
    """실행기에 넘기는 작업. 기대값은 담지 않는다(FR-JDG-06)."""

    code: str
    stdin: str = ""
    seed: int = 0
    limits: ExecLimits
    calls: list[ExecCall] = Field(default_factory=list)
    capture_vars: list[str] = Field(default_factory=list)
    grid: dict[str, Any] | None = None


class ExecError(_Strict):
    type: str
    message: str
    line: int | None = None


class CallResult(_Strict):
    id: str
    ok: bool
    value: Any = None
    error: ExecError | None = None


class VarResult(_Strict):
    ok: bool
    value: Any = None
    reason: str | None = None


class RunnerOutput(_Strict):
    """runner.py가 쓰는 result.json 형식. 이 형식이 아니면 비정상 종료로 본다."""

    status: Literal["ok", "error", "memory"]
    stdout: str
    stdout_truncated: bool
    error: ExecError | None
    calls: list[CallResult]
    vars: dict[str, VarResult]
    actions: list[str]
    stop_reason: str | None


class ExecResult(_Strict):
    status: ExecStatus
    stdout: str = ""
    stdout_truncated: bool = False
    stderr: str = ""
    error: ExecError | None = None
    calls: list[CallResult] = Field(default_factory=list)
    vars: dict[str, VarResult] = Field(default_factory=dict)
    actions: list[str] = Field(default_factory=list)
    stop_reason: str | None = None
    duration_ms: int = 0


class Executor(Protocol):
    def run(self, job: ExecJob) -> ExecResult: ...


class ExecutorConfigError(RuntimeError):
    """실행기 설정 오류. 서버·CLI가 시작하지 않아야 한다."""
