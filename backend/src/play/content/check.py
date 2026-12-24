"""스테이지 검증(FR-STG-02): 모범 답안은 별 3개, 시작 코드는 실패해야 한다. 예측은 FR-LRN-04."""

from dataclasses import dataclass, field
from pathlib import Path

from play.config import Settings
from play.content.loader import ContentError, LoadedStage, load_content
from play.executor.base import Executor
from play.judge.predict import predict_problems
from play.judge.service import effective_time_limit, judge_stage


@dataclass
class StageReport:
    stage_id: str
    path: Path
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


@dataclass
class CheckReport:
    load_errors: list[str] = field(default_factory=list)
    stages: list[StageReport] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.load_errors and all(s.ok for s in self.stages)


def check_stage(loaded: LoadedStage, executor: Executor, settings: Settings) -> StageReport:
    report = StageReport(loaded.id, loaded.path)
    stage = loaded.stage
    if stage.is_predict:
        report.problems.extend(predict_problems(stage, executor, settings))
        return report

    solution = judge_stage(stage, stage.solution, executor, settings, hints_opened=0)
    if solution.stars != 3:
        failed = [c.id for c in solution.checks if not c.passed]
        detail = f"실패한 조건: {', '.join(failed)}" if failed else f"상태 {solution.status}"
        if solution.error is not None:
            detail += f", 에러 {solution.error.type}: {solution.error.message}"
        report.problems.append(f"모범 답안 별점 {solution.stars}개(3개 필요). {detail}")

    starter = judge_stage(stage, stage.starter_code, executor, settings, hints_opened=0)
    if starter.passed:
        report.problems.append("시작 코드가 판정을 통과한다")

    if stage.is_efficiency:
        # 효율 문제(M17): 기기 차이를 견디도록 모범 답안은 제한의 절반 안, 느린 풀이는 실패
        limit_ms = effective_time_limit(stage, settings) * 1000
        if solution.passed and solution.duration_ms > limit_ms / 2:
            report.problems.append(
                f"모범 답안 실행 시간 {solution.duration_ms}ms가 시간 제한의 절반"
                f"({limit_ms / 2:.0f}ms)을 넘는다"
            )
        if stage.slow_solution is None:
            report.problems.append("효율 문제에 slow_solution이 없다")
        else:
            slow = judge_stage(stage, stage.slow_solution, executor, settings, hints_opened=0)
            if slow.passed:
                report.problems.append("slow_solution이 판정을 통과한다(입력이 충분히 크지 않다)")
    return report


def check_content(content_dir: Path, executor: Executor, settings: Settings) -> CheckReport:
    try:
        chapters = load_content(content_dir)
    except ContentError as exc:
        return CheckReport(load_errors=exc.messages)
    report = CheckReport()
    for chapter in chapters:
        for loaded in chapter.stages:
            report.stages.append(check_stage(loaded, executor, settings))
    return report
