"""API 요청·응답 모델(M2 정의서 5.6절)."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

from play.areas import Area
from play.judge.service import JudgeResult
from play.progress import StageState


class CodeRequest(BaseModel):
    code: str


class AnswerRequest(BaseModel):
    """예측 스테이지 답(M20)."""

    choice: int


class UserInfo(BaseModel):
    display_name: str


class ChapterSummary(BaseModel):
    id: str
    title: str
    locked: bool
    stage_count: int
    cleared_count: int
    stars: int
    max_stars: int


class DungeonSummary(BaseModel):
    """던전 전체 기록(M15). 학교 별 합계와 따로다."""

    rooms_total: int
    rooms_cleared: int
    bosses_total: int
    bosses_defeated: int


class ChaptersResponse(BaseModel):
    user: UserInfo
    total_stars: int
    dungeon: DungeonSummary
    continue_stage_id: str | None
    continue_stage_title: str | None
    chapters: list[ChapterSummary]


class StageSummary(BaseModel):
    id: str
    title: str
    type: str
    goal: str
    state: StageState
    best_stars: int


class ChapterDetail(BaseModel):
    id: str
    position: int
    title: str
    intro: str
    locked: bool
    stages: list[StageSummary]
    # 수업 주제 수(M21). 수업이 없으면 0
    lesson_topics: int = 0


class LessonSectionOut(BaseModel):
    title: str
    body: str
    example: str | None


class LessonResponse(BaseModel):
    """수업 화면(M21, FR-LRN-07)."""

    chapter_id: str
    chapter_position: int
    chapter_title: str
    sections: list[LessonSectionOut]
    # 챕터의 열린 미완료 첫 스테이지, 없으면 첫 스테이지
    first_stage_id: str


class StageProgress(BaseModel):
    cleared: bool
    best_stars: int
    hints_opened: int


class StageDetail(BaseModel):
    id: str
    chapter_id: str
    chapter_title: str
    chapter_position: int
    stage_position: int
    type: str
    title: str
    goal: str
    concept: str
    starter_code: str
    draft_code: str | None
    checks: list[dict[str, Any]]
    hints_total: int
    hints_opened: list[str]
    grid: dict[str, Any] | None
    progress: StageProgress
    next_stage_id: str | None
    # 다음 스테이지가 다른 챕터에 있는가(M18)
    next_new_chapter: bool = False
    area: Area = Area.SCHOOL
    is_boss: bool = False
    # 숨은 맵 장 수(M16). 맵 자체는 보내지 않는다
    hidden_maps: int = 0
    # 효율 문제(M17): 적용되는 시간 제한(초), 큰 숨은 입력 수
    time_limit_sec: float = 2.0
    large_cases: int = 0
    efficiency: bool = False
    # 예측 스테이지 출력 선택지(M20). 정답 번호·설명은 보내지 않는다
    choices: list[str] | None = None


class DraftResponse(BaseModel):
    saved_at: datetime


class HintsResponse(BaseModel):
    hints_opened: list[str]
    hints_total: int


class SubmissionProgress(BaseModel):
    cleared: bool
    best_stars: int


class FloorResult(BaseModel):
    """던전 방 제출 뒤 층 기록(M15)."""

    id: str
    number: int
    title: str
    boss_defeated: bool
    conquered: bool
    rooms_cleared: int
    rooms_total: int


class SubmissionResponse(JudgeResult):
    progress: SubmissionProgress
    next_stage_id: str | None
    next_new_chapter: bool = False
    submission_id: int
    hints_opened: int
    area: Area = Area.SCHOOL
    is_boss: bool = False
    floor: FloorResult | None = None


class AnswerResponse(BaseModel):
    """예측 스테이지 답 결과(M20). 틀리면 output·explain이 null이다."""

    correct: bool
    stars: int
    first_try: bool
    output: str | None
    explain: str | None
    hints_opened: int
    progress: SubmissionProgress
    next_stage_id: str | None
    next_new_chapter: bool = False
    submission_id: int
    area: Area = Area.SCHOOL


# ---- M15 던전 ----


class FloorSummary(BaseModel):
    id: str
    number: int
    title: str
    intro: str
    recommended_chapter: int
    rooms_total: int
    rooms_cleared: int
    rooms_perfect: int
    boss_defeated: bool
    conquered: bool


class DungeonResponse(BaseModel):
    summary: DungeonSummary
    floors: list[FloorSummary]


class RoomSummary(BaseModel):
    id: str
    title: str
    type: str
    goal: str
    is_boss: bool
    state: StageState
    perfect: bool


class FloorDetail(BaseModel):
    id: str
    number: int
    title: str
    intro: str
    recommended_chapter: int
    rooms: list[RoomSummary]


# ---- M5 계정 ----


class MeUser(BaseModel):
    id: int
    kind: Literal["guest", "member"]
    display_name: str
    email: str | None


class LoginOptions(BaseModel):
    google: bool


class MeResponse(BaseModel):
    user: MeUser
    login: LoginOptions


class SubmissionRecord(BaseModel):
    id: int
    created_at: datetime
    passed: bool
    stars: int
    status: str
    code: str
    # 예측 스테이지에서 고른 번호(M20). 그 밖에는 null
    choice: int | None = None


class SubmissionsResponse(BaseModel):
    submissions: list[SubmissionRecord]
