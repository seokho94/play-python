"""SQLAlchemy 모델(02 문서 9절 + M2 정의서 5.1절 active 컬럼)."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from play.areas import Area
from play.db import utcnow


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("provider", "provider_uid"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(16))
    display_name: Mapped[str] = mapped_column(String(64))
    provider: Mapped[str | None] = mapped_column(String(32), default=None)
    provider_uid: Mapped[str | None] = mapped_column(String(128), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    # M5: Google 계정 메일, M5 이전 로컬 게스트를 첫 브라우저가 이어받을 수 있는지
    email: Mapped[str | None] = mapped_column(String(255), default=None)
    claimable: Mapped[bool] = mapped_column(Boolean, default=False)


class AuthSession(Base):
    """로그인·게스트 세션(M5). 쿠키 토큰의 SHA-256만 저장한다."""

    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime)


class Chapter(Base):
    __tablename__ = "chapters"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    position: Mapped[int]
    data: Mapped[dict[str, Any]] = mapped_column(JSON)
    version: Mapped[str] = mapped_column(String(16))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    # M15: school(학교 챕터), dungeon(던전 층)
    area: Mapped[str] = mapped_column(String(16), default=Area.SCHOOL)


class Stage(Base):
    __tablename__ = "stages"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    chapter_id: Mapped[str] = mapped_column(ForeignKey("chapters.id"))
    position: Mapped[int]
    type: Mapped[str] = mapped_column(String(8))
    data: Mapped[dict[str, Any]] = mapped_column(JSON)
    version: Mapped[str] = mapped_column(String(16))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Progress(Base):
    __tablename__ = "progress"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    stage_id: Mapped[str] = mapped_column(ForeignKey("stages.id"), primary_key=True)
    cleared: Mapped[bool] = mapped_column(Boolean, default=False)
    best_stars: Mapped[int] = mapped_column(default=0)
    hints_opened: Mapped[int] = mapped_column(default=0)
    draft_code: Mapped[str | None] = mapped_column(Text, default=None)
    cleared_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (
        Index("ix_submissions_user_stage_created", "user_id", "stage_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    stage_id: Mapped[str] = mapped_column(ForeignKey("stages.id"))
    stage_version: Mapped[str] = mapped_column(String(16))
    code: Mapped[str] = mapped_column(Text)
    # 예측 스테이지에서 고른 선택지 번호(M20). 그 밖에는 None
    choice: Mapped[int | None] = mapped_column(default=None)
    status: Mapped[str] = mapped_column(String(16))
    passed: Mapped[bool] = mapped_column(Boolean)
    stars: Mapped[int]
    result: Mapped[dict[str, Any]] = mapped_column(JSON)
    duration_ms: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
