"""요청 의존성: 앱 상태, DB 세션, 현재 사용자."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session, sessionmaker

from play.config import Settings
from play.content.errors import ErrorGuide
from play.executor.base import Executor
from play.models import User

GUEST_NAME = "게스트"


@dataclass
class AppState:
    settings: Settings
    engine: Engine
    session_factory: sessionmaker[Session]
    executor: Executor
    error_guides: dict[str, ErrorGuide]


def get_state(request: Request) -> AppState:
    return request.app.state.play


def get_session(state: Annotated[AppState, Depends(get_state)]) -> Iterator[Session]:
    session = state.session_factory()
    try:
        yield session
    finally:
        session.close()


def current_user(session: Annotated[Session, Depends(get_session)]) -> User:
    """M2~M4: 로컬 게스트 1명(FR-PRG-05). M5에서 인증 사용자로 바꾼다."""
    user = session.scalars(select(User).where(User.kind == "guest").order_by(User.id)).first()
    if user is None:
        user = User(kind="guest", display_name=GUEST_NAME)
        session.add(user)
        session.commit()
    return user


StateDep = Annotated[AppState, Depends(get_state)]
SessionDep = Annotated[Session, Depends(get_session)]
UserDep = Annotated[User, Depends(current_user)]
