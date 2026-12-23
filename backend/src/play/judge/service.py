"""판정 진입점(03 문서 3.2절 순서). 기대값 비교는 실행기 밖, 여기서만 한다."""

from typing import Any

from pydantic import BaseModel, Field

from play.config import CODE_LIMIT_BYTES, Settings
from play.content.schema import (
    CodeCheck,
    FunctionCheck,
    GameCheck,
    OutputCheck,
    Stage,
    VariableCheck,
)
from play.executor.base import ExecCall, ExecError, ExecJob, ExecLimits, ExecResult, Executor
from play.judge import code_checks, game_checks
from play.judge.compare import compare_output
from play.judge.parse import parse_code
from play.judge.stars import compute_stars
from play.judge.values import values_equal
from play.sandbox.game import replay
from play.sandbox.jsonvalue import Unrepresentable, to_json_value


class CaseResult(BaseModel):
    index: int
    args: list[Any]
    kwargs: dict[str, Any]
    expected: Any
    actual: Any = None
    passed: bool
    error: str | None = None
    # JSON을 거치면 6.0과 6이 구분되지 않아 화면용 Python 표기를 함께 보낸다(M11)
    args_repr: str = ""
    expected_repr: str = ""
    actual_repr: str | None = None


class CheckResult(BaseModel):
    id: str
    kind: str
    passed: bool
    bonus: bool
    message: str
    expected: Any = None
    cases: list[CaseResult] | None = None


class JudgeResult(BaseModel):
    passed: bool
    stars: int
    status: str
    stdout: str = ""
    stdout_truncated: bool = False
    stderr: str = ""
    checks: list[CheckResult] = Field(default_factory=list)
    error: ExecError | None = None
    error_guide: dict[str, Any] | None = None  # M2(errors.yaml)
    events: list[dict[str, Any]] | None = None  # 캐릭터 조작형: 서버 재적용 이벤트
    game: dict[str, Any] | None = None  # 캐릭터 조작형: 최종 상태 요약
    duration_ms: int = 0


_NOT_RUN_MESSAGE = {
    "error": "실행이 에러로 끝나 판정하지 않았다",
    "timeout": "시간 제한 안에 끝나지 않아 판정하지 않았다",
    "memory": "메모리를 너무 많이 써서 판정하지 않았다",
    "internal": "실행기 오류로 판정하지 않았다",
}


def effective_time_limit(stage: Stage, settings: Settings) -> float:
    """스테이지 시간 제한(M17). 없으면 서버 설정."""
    return stage.time_limit_sec or settings.time_limit_sec


def build_job(stage: Stage, code: str, settings: Settings) -> ExecJob:
    """기대값(expected)은 넣지 않는다(FR-JDG-06)."""
    calls: list[ExecCall] = []
    capture_vars: list[str] = []
    for check in stage.checks:
        if isinstance(check, FunctionCheck):
            for i, case in enumerate(check.cases):
                calls.append(
                    ExecCall(
                        id=f"{check.id}#{i}",
                        name=check.name,
                        args=case.args,
                        kwargs=case.kwargs,
                        generate=case.generate,
                        gen_seed=case.seed,
                    )
                )
        elif isinstance(check, VariableCheck) and check.name not in capture_vars:
            capture_vars.append(check.name)
    return ExecJob(
        code=code,
        stdin=stage.stdin,
        seed=stage.seed,
        limits=ExecLimits(
            time_sec=effective_time_limit(stage, settings),
            memory_mb=settings.memory_limit_mb,
            stdout_bytes=settings.stdout_limit_bytes,
            stderr_bytes=settings.stderr_limit_bytes,
        ),
        calls=calls,
        capture_vars=capture_vars,
        grid=stage.grid.public() if stage.grid else None,
    )


def _hidden_worlds(stage: Stage, code: str, executor: Executor, settings: Settings) -> list[Any]:
    """숨은 맵마다 같은 코드를 실행해 서버에서 다시 적용한다(M16). 실행이 실패한 맵은 None."""
    if stage.grid is None or not stage.grid.hidden_maps:
        return []
    base = build_job(stage, code, settings).model_copy(update={"calls": [], "capture_vars": []})
    worlds = []
    for map_text in stage.grid.hidden_maps:
        grid = stage.grid.single(map_text)
        result = executor.run(base.model_copy(update={"grid": grid}))
        worlds.append((replay(grid, result.actions) if result.status == "ok" else None, result))
    return worlds


def _show(value: Any) -> str:
    try:
        return repr(to_json_value(value))
    except Unrepresentable:
        return repr(value)


show_value = _show


def args_repr(args: list[Any], kwargs: dict[str, Any]) -> str:
    """호출 인자의 Python 표기: `5, exp=0`."""
    parts = [_show(a) for a in args] + [f"{k}={_show(v)}" for k, v in kwargs.items()]
    return ", ".join(parts)


def _judge_function(check: FunctionCheck, result: ExecResult) -> CheckResult:
    by_id = {call.id: call for call in result.calls}
    visible: list[CaseResult] = []
    passed_count = 0
    hidden_failed = 0
    for i, case in enumerate(check.cases):
        call = by_id.get(f"{check.id}#{i}")
        ok = bool(call and call.ok and values_equal(case.expected, call.value, case.abs_tol))
        if ok:
            passed_count += 1
        elif case.hidden:
            hidden_failed += 1
        if case.hidden:
            continue
        error = None
        if call is None:
            error = "호출 결과가 없다"
        elif not call.ok and call.error is not None:
            error = f"{call.error.type}: {call.error.message}"
        visible.append(
            CaseResult(
                index=i,
                args=case.args,
                kwargs=case.kwargs,
                expected=case.expected,
                actual=call.value if call and call.ok else None,
                passed=ok,
                error=error,
                args_repr=args_repr(case.args, case.kwargs),
                expected_repr=_show(case.expected),
                actual_repr=_show(call.value) if call and call.ok else None,
            )
        )
    total = len(check.cases)
    message = f"테스트 {total}개 중 {passed_count}개 통과"
    if hidden_failed:
        message += f", 숨은 테스트 {hidden_failed}개 실패"
    return CheckResult(
        id=check.id,
        kind=check.kind,
        passed=passed_count == total,
        bonus=check.bonus,
        message=message,
        cases=visible,
    )


def _judge_variable(check: VariableCheck, result: ExecResult) -> CheckResult:
    var = result.vars.get(check.name)
    if var is None or not var.ok:
        reason = var.reason if var and var.reason else f"변수 {check.name}가 없다"
        return CheckResult(
            id=check.id, kind=check.kind, passed=False, bonus=check.bonus, message=reason
        )
    ok = values_equal(check.expected, var.value)
    message = (
        f"{check.name}의 값이 맞다"
        if ok
        else f"{check.name}의 값이 {_show(var.value)}이다. 목표와 다르다"
    )
    return CheckResult(id=check.id, kind=check.kind, passed=ok, bonus=check.bonus, message=message)


def _judge_output(check: OutputCheck, result: ExecResult) -> CheckResult:
    ok, message = compare_output(check.expected, result.stdout)
    if not ok and result.stdout_truncated:
        message += "(출력이 너무 길어 잘렸다)"
    return CheckResult(
        id=check.id,
        kind=check.kind,
        passed=ok,
        bonus=check.bonus,
        message=message,
        expected=check.expected if check.show_expected else None,
    )


def _not_run(check, status: str, message: str | None = None) -> CheckResult:
    expected = check.expected if isinstance(check, OutputCheck) and check.show_expected else None
    return CheckResult(
        id=check.id,
        kind=check.kind,
        passed=False,
        bonus=check.bonus,
        message=message or _NOT_RUN_MESSAGE.get(status, "판정하지 않았다"),
        expected=expected,
    )


def _finish(checks: list[CheckResult], status: str, hints_opened: int, **fields) -> JudgeResult:
    required_ok = all(c.passed for c in checks if not c.bonus)
    passed = status == "ok" and required_ok
    bonus_checks = [c for c in checks if c.bonus]
    stars = compute_stars(
        passed=passed,
        hints_opened=hints_opened,
        has_bonus=bool(bonus_checks),
        bonus_passed=all(c.passed for c in bonus_checks),
    )
    return JudgeResult(passed=passed, stars=stars, status=status, checks=checks, **fields)


def judge_stage(
    stage: Stage,
    code: str,
    executor: Executor,
    settings: Settings,
    hints_opened: int = 0,
) -> JudgeResult:
    if len(code.encode("utf-8")) > CODE_LIMIT_BYTES:
        error = ExecError(
            type="CodeTooLarge", message=f"코드가 {CODE_LIMIT_BYTES // 1024}KB를 넘는다"
        )
        checks = [_not_run(c, "error", "코드가 너무 커서 판정하지 않았다") for c in stage.checks]
        return _finish(checks, "error", hints_opened, error=error)

    parsed = parse_code(code)
    if parsed.error is not None or parsed.tree is None:
        checks = [_not_run(c, "error", "문법 오류로 판정하지 않았다") for c in stage.checks]
        return _finish(checks, "error", hints_opened, error=parsed.error)

    result = executor.run(build_job(stage, code, settings))
    # 실행기가 보고한 상태가 아니라 행동 목록을 서버에서 다시 적용한 결과로 판정한다(FR-GAM-03)
    world = replay(stage.grid.public(), result.actions) if stage.grid else None
    has_game = any(isinstance(c, GameCheck) for c in stage.checks)
    hidden = (
        _hidden_worlds(stage, code, executor, settings)
        if has_game and result.status == "ok"
        else []
    )
    duration_ms = result.duration_ms + sum(r.duration_ms for _, r in hidden)

    checks: list[CheckResult] = []
    for check in stage.checks:
        if isinstance(check, CodeCheck):
            ok, message = code_checks.evaluate(check, parsed.tree, code)
            checks.append(
                CheckResult(
                    id=check.id, kind=check.kind, passed=ok, bonus=check.bonus, message=message
                )
            )
        elif result.status != "ok":
            checks.append(_not_run(check, result.status))
        elif isinstance(check, OutputCheck):
            checks.append(_judge_output(check, result))
        elif isinstance(check, FunctionCheck):
            checks.append(_judge_function(check, result))
        elif isinstance(check, VariableCheck):
            checks.append(_judge_variable(check, result))
        elif isinstance(check, GameCheck) and world is not None:
            ok, message = game_checks.evaluate(check, world)
            if hidden:
                # 숨은 맵은 통과 수만 알린다(어느 맵에서 왜 실패했는지는 숨긴다)
                passed_hidden = sum(
                    1 for w, _ in hidden if w is not None and game_checks.evaluate(check, w)[0]
                )
                ok = ok and passed_hidden == len(hidden)
                message = f"{message} · 숨은 맵 {passed_hidden}/{len(hidden)}"
            checks.append(
                CheckResult(
                    id=check.id, kind=check.kind, passed=ok, bonus=check.bonus, message=message
                )
            )

    return _finish(
        checks,
        result.status,
        hints_opened,
        stdout=result.stdout,
        stdout_truncated=result.stdout_truncated,
        stderr=result.stderr,
        error=result.error,
        duration_ms=duration_ms,
        events=world.events if world else None,
        game=world.summary() if world else None,
    )


class RunResult(BaseModel):
    """실행 결과(M8): 판정 없이 관찰값만. checks·passed·stars가 없다."""

    status: str
    stdout: str = ""
    stdout_truncated: bool = False
    stderr: str = ""
    error: ExecError | None = None
    error_guide: dict[str, Any] | None = None
    events: list[dict[str, Any]] | None = None
    game: dict[str, Any] | None = None
    duration_ms: int = 0


def run_code(stage: Stage, code: str, executor: Executor, settings: Settings) -> RunResult:
    """플레이어 코드를 스크립트로만 실행한다. 함수 테스트 입력(숨은 케이스 포함)은 쓰지 않는다."""
    if len(code.encode("utf-8")) > CODE_LIMIT_BYTES:
        return RunResult(
            status="error",
            error=ExecError(
                type="CodeTooLarge", message=f"코드가 {CODE_LIMIT_BYTES // 1024}KB를 넘는다"
            ),
        )
    parsed = parse_code(code)
    if parsed.error is not None:
        return RunResult(status="error", error=parsed.error)
    job = build_job(stage, code, settings).model_copy(update={"calls": [], "capture_vars": []})
    result = executor.run(job)
    world = replay(stage.grid.public(), result.actions) if stage.grid else None
    return RunResult(
        status=result.status,
        stdout=result.stdout,
        stdout_truncated=result.stdout_truncated,
        stderr=result.stderr,
        error=result.error,
        events=world.events if world else None,
        game=world.summary() if world else None,
        duration_ms=result.duration_ms,
    )
