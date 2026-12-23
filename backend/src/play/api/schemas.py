"""API 요청·응답 모델(M2 정의서 5.6절)."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

from play.judge.service import JudgeResult


class CodeRequest(BaseModel):
    code: str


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


class ChaptersResponse(BaseModel):
    user: UserInfo
    total_stars: int
    continue_stage_id: str | None
    continue_stage_title: str | None
    chapters: list[ChapterSummary]


class StageSummary(BaseModel):
    id: str
    title: str
    type: str
    goal: str
    state: Literal["locked", "open", "cleared"]
    best_stars: int


class ChapterDetail(BaseModel):
    id: str
    position: int
    title: str
    intro: str
    locked: bool
    stages: list[StageSummary]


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


class DraftResponse(BaseModel):
    saved_at: datetime


class HintsResponse(BaseModel):
    hints_opened: list[str]
    hints_total: int


class SubmissionProgress(BaseModel):
    cleared: bool
    best_stars: int


class SubmissionResponse(JudgeResult):
    progress: SubmissionProgress
    next_stage_id: str | None
    submission_id: int
    hints_opened: int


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


class SubmissionsResponse(BaseModel):
    submissions: list[SubmissionRecord]
