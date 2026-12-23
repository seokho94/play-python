"""API 엔드포인트(M2 정의서 5.6절).

판정이 있는 엔드포인트는 동기 함수로 둔다. FastAPI가 스레드 풀에서 실행하므로
실행기 대기가 이벤트 루프를 막지 않는다.
"""

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from play.api.deps import SessionDep, StateDep, UserDep
from play.api.schemas import (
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
from play.config import CODE_LIMIT_BYTES
from play.content.errors import find_guide
from play.content.schema import CodeCheck, FunctionCheck, GameCheck, OutputCheck, VariableCheck
from play.content.schema import Stage as StageModel
from play.db import utcnow
from play.judge.service import (
    RunResult,
    args_repr,
    effective_time_limit,
    judge_stage,
    run_code,
    show_value,
)
from play.models import Progress, Stage, Submission, User
from play.progress import Course, apply_result, load_course

router = APIRouter()
submission_log = logging.getLogger("play.submissions")
run_log = logging.getLogger("play.runs")


def _course(session: Session, user: User) -> Course:
    return load_course(session, user.id)


def _stage_or_error(course: Course, stage_id: str) -> Stage:
    stage = next((s for s in course.stages if s.id == stage_id), None)
    if stage is None:
        raise HTTPException(404, "없는 스테이지다")
    if not course.is_open(stage_id):
        raise HTTPException(403, "잠긴 스테이지다")
    return stage


def _check_code_size(code: str) -> None:
    if len(code.encode("utf-8")) > CODE_LIMIT_BYTES:
        raise HTTPException(413, f"코드가 {CODE_LIMIT_BYTES:,}바이트를 넘는다")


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
                max_stars=len(stages) * 3,
            )
        )
    continue_id = course.continue_stage_id()
    continue_title = next((s.data["title"] for s in course.stages if s.id == continue_id), None)
    return ChaptersResponse(
        user=UserInfo(display_name=user.display_name),
        total_stars=sum(c.stars for c in chapters),
        dungeon=_dungeon_summary(course),
        continue_stage_id=continue_id,
        continue_stage_title=continue_title,
        chapters=chapters,
    )


@router.get("/chapters/{chapter_id}", response_model=ChapterDetail)
def get_chapter(chapter_id: str, session: SessionDep, user: UserDep) -> ChapterDetail:
    course = _course(session, user)
    chapter = next((c for c in course.school_chapters if c.id == chapter_id), None)
    if chapter is None:
        raise HTTPException(404, "없는 챕터다")
    stages = course.chapter_stages(chapter_id)
    opened = course.open_map()
    if not stages or not opened[stages[0].id]:
        raise HTTPException(403, "잠긴 챕터다")
    summaries = []
    for stage in stages:
        if course.cleared(stage.id):
            state = "cleared"
        elif opened[stage.id]:
            state = "open"
        else:
            state = "locked"
        summaries.append(
            StageSummary(
                id=stage.id,
                title=stage.data["title"],
                type=stage.type,
                goal=stage.data["goal"],
                state=state,
                best_stars=course.best_stars(stage.id),
            )
        )
    return ChapterDetail(
        id=chapter.id,
        position=course.school_chapters.index(chapter) + 1,
        title=chapter.data["title"],
        intro=chapter.data["intro"],
        locked=False,
        stages=summaries,
    )


@router.get("/stages/{stage_id}", response_model=StageDetail)
def get_stage(stage_id: str, session: SessionDep, user: UserDep, state: StateDep) -> StageDetail:
    course = _course(session, user)
    row = _stage_or_error(course, stage_id)
    stage = StageModel.model_validate(row.data)
    chapter = next(c for c in course.chapters if c.id == row.chapter_id)
    progress = course.progress.get(stage_id)
    hints_opened = progress.hints_opened if progress else 0
    group = course.floors if chapter.area == "dungeon" else course.school_chapters
    return StageDetail(
        id=row.id,
        chapter_id=row.chapter_id,
        chapter_title=chapter.data["title"],
        chapter_position=group.index(chapter) + 1,
        stage_position=course.chapter_stages(row.chapter_id).index(row) + 1,
        type=stage.type,
        title=stage.title,
        goal=stage.goal,
        concept=stage.concept,
        starter_code=stage.starter_code,
        draft_code=progress.draft_code if progress else None,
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
        area="dungeon" if chapter.area == "dungeon" else "school",
        is_boss=course.is_boss(stage_id),
    )


@router.put("/stages/{stage_id}/draft", response_model=DraftResponse)
def save_draft(
    stage_id: str,
    body: CodeRequest,
    session: SessionDep,
    user: UserDep,
) -> DraftResponse:
    course = _course(session, user)
    _stage_or_error(course, stage_id)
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
            )
            for r in rows
        ]
    )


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
    existing = course.progress.get(stage_id)
    hints_opened = existing.hints_opened if existing else 0

    # 판정 중에는 DB 쓰기를 열어 두지 않는다(SQLite 쓰기 잠금)
    result = judge_stage(stage, body.code, state.executor, state.settings, hints_opened)

    progress = _progress_row(session, course, user, stage_id)
    progress.draft_code = body.code
    apply_result(progress, result.passed, result.stars)
    progress.updated_at = utcnow()
    guide = find_guide(state.error_guides, result.passed, result.status, result.error)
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
    chapter = next(c for c in after.chapters if c.id == row.chapter_id)
    floor = None
    if chapter.area == "dungeon":
        record = after.floor_record(chapter)
        floor = FloorResult(
            id=chapter.id,
            number=after.floors.index(chapter) + 1,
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
        submission_id=submission.id,
        hints_opened=hints_opened,
        area="dungeon" if chapter.area == "dungeon" else "school",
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
    rooms = []
    for room in course.chapter_stages(floor.id):
        if course.cleared(room.id):
            state = "cleared"
        elif opened[room.id]:
            state = "open"
        else:
            state = "locked"
        rooms.append(
            RoomSummary(
                id=room.id,
                title=room.data["title"],
                type=room.type,
                goal=room.data["goal"],
                is_boss=course.is_boss(room.id),
                state=state,
                perfect=course.perfect(room.id),
            )
        )
    return FloorDetail(
        id=floor.id,
        number=course.floors.index(floor) + 1,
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

    # 실행 중에는 DB 쓰기를 열어 두지 않는다(SQLite 쓰기 잠금)
    result = run_code(stage, body.code, state.executor, state.settings)

    progress = _progress_row(session, course, user, stage_id)
    progress.draft_code = body.code
    progress.updated_at = utcnow()
    session.commit()
    result.error_guide = find_guide(state.error_guides, False, result.status, result.error)
    run_log.info(
        "run user=%s stage=%s status=%s ms=%s", user.id, stage_id, result.status, result.duration_ms
    )
    return result
