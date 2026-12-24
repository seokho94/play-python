"""예측 스테이지(M20, FR-LRN-01~04). 답 판정은 실행기를 쓰지 않고, 정답은 콘텐츠 검사가 보증한다."""

from pydantic import BaseModel

from play.config import Settings
from play.content.schema import Stage
from play.executor.base import Executor
from play.judge.compare import normalize_output
from play.judge.service import run_code
from play.judge.stars import compute_predict_stars


class AnswerResult(BaseModel):
    correct: bool
    stars: int
    first_try: bool
    # 맞혔을 때만 채운다. 틀린 답에 정답 정보를 주지 않는다(FR-LRN-02)
    output: str | None = None
    explain: str | None = None


def judge_answer(stage: Stage, choice: int, hints_opened: int, first_try: bool) -> AnswerResult:
    assert stage.choices is not None and stage.answer is not None
    correct = choice == stage.answer
    stars = compute_predict_stars(correct, hints_opened, first_try)
    if not correct:
        return AnswerResult(correct=False, stars=stars, first_try=first_try)
    return AnswerResult(
        correct=True,
        stars=stars,
        first_try=first_try,
        output=stage.choices[stage.answer],
        explain=stage.explain,
    )


def predict_problems(stage: Stage, executor: Executor, settings: Settings) -> list[str]:
    """코드를 실제로 실행해 정답 선택지가 출력과 같고 다른 선택지는 다른지 본다(FR-LRN-04)."""
    assert stage.choices is not None and stage.answer is not None
    result = run_code(stage, stage.starter_code, executor, settings)
    if result.status != "ok":
        detail = f"{result.error.type}: {result.error.message}" if result.error else result.status
        return [f"예측 코드가 정상으로 끝나지 않는다({detail})"]
    actual = normalize_output(result.stdout)
    problems = []
    if normalize_output(stage.choices[stage.answer]) != actual:
        problems.append(f"예측 정답(choices {stage.answer}번)이 실제 출력과 다르다")
    for i, choice in enumerate(stage.choices):
        if i != stage.answer and normalize_output(choice) == actual:
            problems.append(f"선택지 {i}번이 실제 출력과 같다(오답이어야 한다)")
    return problems
