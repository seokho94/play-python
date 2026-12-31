"""스테이지 검증(FR-STG-02): 모범 답안은 별 3개, 시작 코드는 실패해야 한다. 예측은 FR-LRN-04."""

from dataclasses import dataclass, field
from pathlib import Path

from play.config import Settings
from play.content.loader import ContentError, LoadedChapter, LoadedStage, load_content
from play.executor.base import Executor
from play.judge.misconceptions import code_patterns
from play.judge.parse import parse_code
from play.judge.predict import predict_problems
from play.judge.service import effective_time_limit, judge_stage, run_plain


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
    # 수업 예제 검사(M21). stage_id 자리에 "ch01 수업"을 쓴다
    lessons: list[StageReport] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return (
            not self.load_errors
            and all(s.ok for s in self.stages)
            and all(lesson.ok for lesson in self.lessons)
        )


def check_lesson(chapter: LoadedChapter, executor: Executor, settings: Settings) -> StageReport:
    """수업 예제는 모두 정상으로 끝나야 한다(M21, FR-LRN-07). 입력이 없어 input()은 에러다."""
    report = StageReport(f"{chapter.id} 수업", chapter.path)
    lesson = getattr(chapter.chapter, "lesson", None) or []
    for i, section in enumerate(lesson, start=1):
        if section.example is None:
            continue
        result = run_plain(section.example, executor, settings)
        if result.status != "ok":
            error = result.error
            detail = f"{error.type}: {error.message}" if error else result.status
            report.problems.append(f"수업 {i}번 예제가 정상으로 끝나지 않는다({detail})")
    return report


def solution_misconceptions(stage) -> list[str]:
    """모범 답안에서 코드 패턴 오개념이 잡히면 문제다(M23, FR-LRN-10)."""
    tree = parse_code(stage.solution).tree
    if tree is None:
        return []
    found = code_patterns(tree, has_function_check=stage.has_function_check)
    return [f"모범 답안에서 오개념 {f.key}가 잡힌다({f.line}번째 줄)" for f in found]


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

    report.problems.extend(solution_misconceptions(stage))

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
        if getattr(chapter.chapter, "lesson", None):
            report.lessons.append(check_lesson(chapter, executor, settings))
        for loaded in chapter.stages:
            report.stages.append(check_stage(loaded, executor, settings))
    return report
