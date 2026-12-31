"""API 엔드포인트(M2 정의서 5.6절).

판정이 있는 엔드포인트는 동기 함수로 둔다. FastAPI가 스레드 풀에서 실행하므로
실행기 대기가 이벤트 루프를 막지 않는다.
"""

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from play.api.deps import AppState, SessionDep, StateDep, UserDep
from play.api.schemas import (
    AnswerRequest,
    AnswerResponse,
    ChapterDetail,
    ChaptersResponse,
    ChapterSummary,
    CodeRequest,
    DraftResponse,
    DungeonResponse,
    DungeonSummary,
    FloorDetail,
    FloorResult,
    FloorSummary,
    HintsResponse,
    LessonResponse,
    LessonSectionOut,
    RoomSummary,
    StageDetail,
    StageProgress,
    StageSummary,
    SubmissionProgress,
    SubmissionRecord,
    SubmissionResponse,
    SubmissionsResponse,
    UserInfo,
)
from play.areas import Area
from play.content.errors import find_guide
from play.content.misconceptions import describe
from play.content.schema import (
    ChangeCheck,
    CodeCheck,
    FunctionCheck,
    GameCheck,
    OutputCheck,
    VariableCheck,
)
from play.content.schema import Stage as StageModel
from play.db import utcnow
from play.judge.misconceptions import PublicCase, PublicCheck, detect
from play.judge.parse import parse_code
from play.judge.predict import judge_answer
from play.judge.service import (
    CODE_TOO_LARGE_MESSAGE,
    CheckResult,
    RunResult,
    args_repr,
    code_too_large,
    effective_time_limit,
    judge_stage,
    run_code,
    run_plain,
    show_value,
)
from play.judge.stars import MAX_STARS
from play.models import Chapter, Progress, Stage, Submission, User
from play.progress import Course, apply_result, load_course

router = APIRouter()
submission_log = logging.getLogger("play.submissions")
run_log = logging.getLogger("play.runs")


def _course(session: Session, user: User) -> Course:
    return load_course(session, user.id)


def _stage_or_error(course: Course, stage_id: str) -> Stage:
    stage = course.stage(stage_id)
    if stage is None:
        raise HTTPException(404, "없는 스테이지다")
    if not course.is_open(stage_id):
        raise HTTPException(403, "잠긴 스테이지다")
    return stage


PREDICT_ONLY = "예측 스테이지가 아니다"
USE_ANSWERS = "예측 스테이지는 답하기를 쓴다"
ANSWER_FIRST = "먼저 답을 고른다"
NO_DRAFT = "예측 스테이지는 작성 중 코드를 저장하지 않는다"


def _not_predict(stage: StageModel, message: str) -> None:
    if stage.is_predict:
        raise HTTPException(400, message)


def _check_code_size(code: str) -> None:
    if code_too_large(code):
        raise HTTPException(413, CODE_TOO_LARGE_MESSAGE)


def _progress_row(session: Session, course: Course, user: User, stage_id: str) -> Progress:
    row = course.progress.get(stage_id)
    if row is None:
        row = Progress(
            user_id=user.id, stage_id=stage_id, cleared=False, best_stars=0, hints_opened=0
        )
        session.add(row)
        course.progress[stage_id] = row
    return row


def public_checks(stage: StageModel) -> list[dict[str, Any]]:
    """화면에 보여줄 조건. 숨은 케이스, 비공개 기대 출력, 변수 기대값은 넣지 않는다."""
    result: list[dict[str, Any]] = []
    for check in stage.checks:
        item: dict[str, Any] = {"id": check.id, "kind": check.kind, "bonus": check.bonus}
        if isinstance(check, OutputCheck):
            if check.show_expected:
                item["expected"] = check.expected
        elif isinstance(check, FunctionCheck):
            item["name"] = check.name
            item["cases"] = [
                {
                    "args": c.args,
                    "kwargs": c.kwargs,
                    "expected": c.expected,
                    "args_repr": args_repr(c.args, c.kwargs),
                    "expected_repr": show_value(c.expected),
                }
                for c in check.cases
                if not c.hidden
            ]
            item["hidden_count"] = sum(1 for c in check.cases if c.hidden)
        elif isinstance(check, VariableCheck):
            item["name"] = check.name
        elif isinstance(check, GameCheck):
            item["goal"] = check.goal
        elif isinstance(check, CodeCheck):
            item["require"] = check.require
            item["forbid"] = check.forbid
            item["max_lines"] = check.max_lines
        elif isinstance(check, ChangeCheck):
            item["max_lines"] = check.max_lines
        result.append(item)
    return result


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/chapters", response_model=ChaptersResponse)
def list_chapters(session: SessionDep, user: UserDep) -> ChaptersResponse:
    course = _course(session, user)
    opened = course.open_map()
    chapters = []
    for chapter in course.school_chapters:
        stages = course.chapter_stages(chapter.id)
        chapters.append(
            ChapterSummary(
                id=chapter.id,
                title=chapter.data["title"],
                locked=not stages or not opened[stages[0].id],
                stage_count=len(stages),
                cleared_count=sum(1 for s in stages if course.cleared(s.id)),
                stars=sum(course.best_stars(s.id) for s in stages),
                max_stars=len(stages) * MAX_STARS,
            )
        )
    continue_id = course.continue_stage_id()
    continue_stage = course.stage(continue_id) if continue_id else None
    continue_title = continue_stage.data["title"] if continue_stage else None
    return ChaptersResponse(
        user=UserInfo(display_name=user.display_name),
        total_stars=sum(c.stars for c in chapters),
        dungeon=_dungeon_summary(course),
        continue_stage_id=continue_id,
        continue_stage_title=continue_title,
        chapters=chapters,
    )


def _open_school_chapter(course: Course, chapter_id: str) -> tuple[Chapter, list[Stage], dict]:
    """학교 챕터와 그 스테이지, 열림 표. 없으면 404, 잠겼으면 403."""
    chapter = next((c for c in course.school_chapters if c.id == chapter_id), None)
    if chapter is None:
        raise HTTPException(404, "없는 챕터다")
    stages = course.chapter_stages(chapter_id)
    opened = course.open_map()
    if not stages or not opened[stages[0].id]:
        raise HTTPException(403, "잠긴 챕터다")
    return chapter, stages, opened


@router.get("/chapters/{chapter_id}", response_model=ChapterDetail)
def get_chapter(chapter_id: str, session: SessionDep, user: UserDep) -> ChapterDetail:
    course = _course(session, user)
    chapter, stages, opened = _open_school_chapter(course, chapter_id)
    summaries = [
        StageSummary(
            id=stage.id,
            title=stage.data["title"],
            type=stage.type,
            goal=stage.data["goal"],
            state=course.state(stage.id, opened),
            best_stars=course.best_stars(stage.id),
        )
        for stage in stages
    ]
    return ChapterDetail(
        id=chapter.id,
        position=course.position(chapter),
        title=chapter.data["title"],
        intro=chapter.data["intro"],
        locked=False,
        stages=summaries,
        lesson_topics=len(chapter.data.get("lesson") or []),
    )


@router.get("/stages/{stage_id}", response_model=StageDetail)
def get_stage(stage_id: str, session: SessionDep, user: UserDep, state: StateDep) -> StageDetail:
    course = _course(session, user)
    row = _stage_or_error(course, stage_id)
    stage = StageModel.model_validate(row.data)
    chapter = course.chapter_of(row)
    progress = course.progress.get(stage_id)
    hints_opened = progress.hints_opened if progress else 0
    return StageDetail(
        id=row.id,
        chapter_id=row.chapter_id,
        chapter_title=chapter.data["title"],
        chapter_position=course.position(chapter),
        stage_position=course.chapter_stages(row.chapter_id).index(row) + 1,
        type=stage.type,
        title=stage.title,
        goal=stage.goal,
        concept=stage.concept,
        starter_code=stage.starter_code,
        draft_code=progress.draft_code if progress and not stage.is_predict else None,
        checks=public_checks(stage),
        hints_total=len(stage.hints),
        hints_opened=stage.hints[:hints_opened],
        grid=stage.grid.public() if stage.grid else None,
        hidden_maps=len(stage.grid.hidden_maps) if stage.grid else 0,
        time_limit_sec=effective_time_limit(stage, state.settings),
        large_cases=stage.large_cases,
        efficiency=stage.is_efficiency,
        progress=StageProgress(
            cleared=course.cleared(stage_id),
            best_stars=course.best_stars(stage_id),
            hints_opened=hints_opened,
        ),
        next_stage_id=course.next_stage_id(stage_id),
        next_new_chapter=course.next_new_chapter(stage_id),
        area=Area(chapter.area),
        is_boss=course.is_boss(stage_id),
        choices=stage.choices,
    )


@router.put("/stages/{stage_id}/draft", response_model=DraftResponse)
def save_draft(
    stage_id: str,
    body: CodeRequest,
    session: SessionDep,
    user: UserDep,
) -> DraftResponse:
    course = _course(session, user)
    stage_row = _stage_or_error(course, stage_id)
    _not_predict(StageModel.model_validate(stage_row.data), NO_DRAFT)
    _check_code_size(body.code)
    row = _progress_row(session, course, user, stage_id)
    row.draft_code = body.code
    row.updated_at = utcnow()
    session.commit()
    return DraftResponse(saved_at=row.updated_at)


@router.post("/stages/{stage_id}/hints/next", response_model=HintsResponse)
def open_next_hint(stage_id: str, session: SessionDep, user: UserDep) -> HintsResponse:
    course = _course(session, user)
    row = _stage_or_error(course, stage_id)
    hints = StageModel.model_validate(row.data).hints
    progress = _progress_row(session, course, user, stage_id)
    progress.hints_opened = min(len(hints), progress.hints_opened + 1)
    session.commit()
    return HintsResponse(hints_opened=hints[: progress.hints_opened], hints_total=len(hints))


SUBMISSION_HISTORY_LIMIT = 20


@router.get("/stages/{stage_id}/submissions", response_model=SubmissionsResponse)
def list_submissions(stage_id: str, session: SessionDep, user: UserDep) -> SubmissionsResponse:
    """내 제출 기록, 최신순 20개(FR-ACC-03)."""
    course = _course(session, user)
    _stage_or_error(course, stage_id)
    rows = session.scalars(
        select(Submission)
        .where(Submission.user_id == user.id, Submission.stage_id == stage_id)
        .order_by(Submission.created_at.desc(), Submission.id.desc())
        .limit(SUBMISSION_HISTORY_LIMIT)
    ).all()
    return SubmissionsResponse(
        submissions=[
            SubmissionRecord(
                id=r.id,
                created_at=r.created_at,
                passed=r.passed,
                stars=r.stars,
                status=r.status,
                code=r.code,
                choice=r.choice,
            )
            for r in rows
        ]
    )


def _misconceptions(
    state: AppState,
    stage: StageModel,
    code: str,
    result: RunResult,
    checks: list[CheckResult] | None,
) -> list[dict[str, Any]]:
    """오개념 설명(M23). 화면에 보내는 값(보이는 케이스, 보여주는 기대 출력)만 넘긴다."""
    names = stage.function_names
    public = None
    if checks is not None:
        public = [
            PublicCheck(
                kind=c.kind,
                passed=c.passed,
                function_name=names.get(c.id),
                expected_output=c.expected if c.kind == "output" else None,
                cases=tuple(
                    PublicCase(expected=x.expected, actual=x.actual, passed=x.passed, error=x.error)
                    for x in c.cases or []
                ),
            )
            for c in checks
        ]
    found = detect(
        parse_code(code).tree,
        status=result.status,
        error=result.error,
        stdout=result.stdout,
        has_function_check=stage.has_function_check,
        checks=public,
    )
    return describe(state.misconceptions, found)


@router.post("/stages/{stage_id}/submissions", response_model=SubmissionResponse)
def submit(
    stage_id: str,
    body: CodeRequest,
    state: StateDep,
    session: SessionDep,
    user: UserDep,
) -> SubmissionResponse:
    course = _course(session, user)
    row = _stage_or_error(course, stage_id)
    _check_code_size(body.code)
    stage = StageModel.model_validate(row.data)
    _not_predict(stage, USE_ANSWERS)
    existing = course.progress.get(stage_id)
    hints_opened = existing.hints_opened if existing else 0

    # 판정 중에는 DB 쓰기를 열어 두지 않는다(SQLite 쓰기 잠금)
    result = judge_stage(stage, body.code, state.executor, state.settings, hints_opened)

    progress = _progress_row(session, course, user, stage_id)
    progress.draft_code = body.code
    apply_result(progress, result.passed, result.stars)
    progress.updated_at = utcnow()
    guide = find_guide(state.error_guides, result.passed, result.status, result.error)
    if not result.passed:
        result.misconceptions = _misconceptions(state, stage, body.code, result, result.checks)
    data = result.model_dump(mode="json")
    data["error_guide"] = guide
    submission = Submission(
        user_id=user.id,
        stage_id=stage_id,
        stage_version=row.version,
        code=body.code,
        status=result.status,
        passed=result.passed,
        stars=result.stars,
        result=data,
        duration_ms=result.duration_ms,
    )
    session.add(submission)
    session.commit()
    # 다음 방·층 기록은 이번 결과를 반영해 계산한다(던전 보스가 이번에 열릴 수 있다)
    after = _course(session, user)
    next_stage_id = after.next_stage_id(stage_id)
    chapter = after.chapter_of(row)
    floor = None
    if chapter.area == Area.DUNGEON:
        record = after.floor_record(chapter)
        floor = FloorResult(
            id=chapter.id,
            number=after.position(chapter),
            title=chapter.data["title"],
            boss_defeated=record.boss_defeated,
            conquered=record.conquered,
            rooms_cleared=record.rooms_cleared,
            rooms_total=record.rooms_total,
        )
    submission_log.info(
        "submission user=%s stage=%s status=%s passed=%s stars=%s ms=%s",
        user.id,
        stage_id,
        result.status,
        str(result.passed).lower(),
        result.stars,
        result.duration_ms,
    )
    return SubmissionResponse(
        **data,
        progress=SubmissionProgress(cleared=progress.cleared, best_stars=progress.best_stars),
        next_stage_id=next_stage_id,
        next_new_chapter=after.next_new_chapter(stage_id),
        submission_id=submission.id,
        hints_opened=hints_opened,
        area=Area(chapter.area),
        is_boss=after.is_boss(stage_id),
        floor=floor,
    )


# ---- M15 던전 ----


def _dungeon_summary(course: Course) -> DungeonSummary:
    records = [course.floor_record(f) for f in course.floors]
    return DungeonSummary(
        rooms_total=sum(r.rooms_total for r in records),
        rooms_cleared=sum(r.rooms_cleared for r in records),
        bosses_total=len(records),
        bosses_defeated=sum(1 for r in records if r.boss_defeated),
    )


@router.get("/dungeon", response_model=DungeonResponse)
def get_dungeon(session: SessionDep, user: UserDep) -> DungeonResponse:
    course = _course(session, user)
    floors = []
    for number, floor in enumerate(course.floors, start=1):
        record = course.floor_record(floor)
        floors.append(
            FloorSummary(
                id=floor.id,
                number=number,
                title=floor.data["title"],
                intro=floor.data["intro"],
                recommended_chapter=floor.data["recommended_chapter"],
                rooms_total=record.rooms_total,
                rooms_cleared=record.rooms_cleared,
                rooms_perfect=record.rooms_perfect,
                boss_defeated=record.boss_defeated,
                conquered=record.conquered,
            )
        )
    return DungeonResponse(summary=_dungeon_summary(course), floors=floors)


@router.get("/dungeon/{floor_id}", response_model=FloorDetail)
def get_floor(floor_id: str, session: SessionDep, user: UserDep) -> FloorDetail:
    course = _course(session, user)
    floor = next((f for f in course.floors if f.id == floor_id), None)
    if floor is None:
        raise HTTPException(404, "없는 층이다")
    opened = course.open_map()
    rooms = [
        RoomSummary(
            id=room.id,
            title=room.data["title"],
            type=room.type,
            goal=room.data["goal"],
            is_boss=course.is_boss(room.id),
            state=course.state(room.id, opened),
            perfect=course.perfect(room.id),
        )
        for room in course.chapter_stages(floor.id)
    ]
    return FloorDetail(
        id=floor.id,
        number=course.position(floor),
        title=floor.data["title"],
        intro=floor.data["intro"],
        recommended_chapter=floor.data["recommended_chapter"],
        rooms=rooms,
    )


@router.post("/stages/{stage_id}/runs", response_model=RunResult)
def run(
    stage_id: str, body: CodeRequest, state: StateDep, session: SessionDep, user: UserDep
) -> RunResult:
    """실행(M8): 판정·별·진행·제출 기록 없이 출력·에러·재생만 돌려준다."""
    course = _course(session, user)
    row = _stage_or_error(course, stage_id)
    _check_code_size(body.code)
    stage = StageModel.model_validate(row.data)
    # 예측 스테이지는 맞히기 전에 실행해 답을 알아내지 못하게 한다(FR-LRN-01)
    if stage.is_predict and not course.cleared(stage_id):
        raise HTTPException(409, ANSWER_FIRST)

    # 실행 중에는 DB 쓰기를 열어 두지 않는다(SQLite 쓰기 잠금)
    result = run_code(stage, body.code, state.executor, state.settings)

    if not stage.is_predict:
        progress = _progress_row(session, course, user, stage_id)
        progress.draft_code = body.code
        progress.updated_at = utcnow()
        session.commit()
    result.error_guide = find_guide(state.error_guides, False, result.status, result.error)
    result.misconceptions = _misconceptions(state, stage, body.code, result, None)
    run_log.info(
        "run user=%s stage=%s status=%s ms=%s", user.id, stage_id, result.status, result.duration_ms
    )
    return result


# ---- M20 예측 스테이지 ----


@router.post("/stages/{stage_id}/answers", response_model=AnswerResponse)
def answer(
    stage_id: str, body: AnswerRequest, session: SessionDep, user: UserDep
) -> AnswerResponse:
    """예측 스테이지 답하기(FR-LRN-01~03). 실행기를 쓰지 않는다."""
    course = _course(session, user)
    row = _stage_or_error(course, stage_id)
    stage = StageModel.model_validate(row.data)
    if not stage.is_predict or stage.choices is None:
        raise HTTPException(400, PREDICT_ONLY)
    if not 0 <= body.choice < len(stage.choices):
        raise HTTPException(422, "없는 선택지다")
    existing = course.progress.get(stage_id)
    hints_opened = existing.hints_opened if existing else 0
    # 첫 답: 이 스테이지에 남긴 답 기록이 아직 없다(L4)
    earlier = session.scalar(
        select(Submission.id)
        .where(Submission.user_id == user.id, Submission.stage_id == stage_id)
        .limit(1)
    )
    result = judge_answer(stage, body.choice, hints_opened, first_try=earlier is None)

    progress = _progress_row(session, course, user, stage_id)
    apply_result(progress, result.correct, result.stars)
    progress.updated_at = utcnow()
    submission = Submission(
        user_id=user.id,
        stage_id=stage_id,
        stage_version=row.version,
        code=stage.starter_code,
        choice=body.choice,
        status="ok",
        passed=result.correct,
        stars=result.stars,
        result=result.model_dump(mode="json"),
        duration_ms=0,
    )
    session.add(submission)
    session.commit()
    after = _course(session, user)
    submission_log.info(
        "answer user=%s stage=%s choice=%s correct=%s stars=%s",
        user.id,
        stage_id,
        body.choice,
        str(result.correct).lower(),
        result.stars,
    )
    return AnswerResponse(
        **result.model_dump(),
        hints_opened=hints_opened,
        progress=SubmissionProgress(cleared=progress.cleared, best_stars=progress.best_stars),
        next_stage_id=after.next_stage_id(stage_id),
        next_new_chapter=after.next_new_chapter(stage_id),
        submission_id=submission.id,
        area=Area(after.chapter_of(row).area),
    )


# ---- M21 수업 화면 ----


def _lesson(course: Course, chapter_id: str) -> tuple[Chapter, list[Stage], dict, list[dict]]:
    chapter, stages, opened = _open_school_chapter(course, chapter_id)
    sections = chapter.data.get("lesson") or []
    if not sections:
        raise HTTPException(404, "수업이 없는 챕터다")
    return chapter, stages, opened, sections


@router.get("/chapters/{chapter_id}/lesson", response_model=LessonResponse)
def get_lesson(chapter_id: str, session: SessionDep, user: UserDep) -> LessonResponse:
    """수업 화면(FR-LRN-07). 수업은 잠금·진행에 영향을 주지 않는다."""
    course = _course(session, user)
    chapter, stages, opened, sections = _lesson(course, chapter_id)
    first = next((s for s in stages if opened[s.id] and not course.cleared(s.id)), stages[0])
    return LessonResponse(
        chapter_id=chapter.id,
        chapter_position=course.position(chapter),
        chapter_title=chapter.data["title"],
        sections=[
            LessonSectionOut(title=x["title"], body=x["body"], example=x.get("example"))
            for x in sections
        ],
        first_stage_id=first.id,
    )


@router.post("/chapters/{chapter_id}/lesson/runs", response_model=RunResult)
def run_lesson(
    chapter_id: str, body: CodeRequest, state: StateDep, session: SessionDep, user: UserDep
) -> RunResult:
    """수업 예제 실행: 판정·진행·제출 기록·작성 중 코드 저장 없음."""
    course = _course(session, user)
    _lesson(course, chapter_id)
    _check_code_size(body.code)
    result = run_plain(body.code, state.executor, state.settings)
    result.error_guide = find_guide(state.error_guides, False, result.status, result.error)
    run_log.info(
        "lesson run user=%s chapter=%s status=%s ms=%s",
        user.id,
        chapter_id,
        result.status,
        result.duration_ms,
    )
    return result
