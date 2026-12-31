"""요청 의존성: 앱 상태, DB 세션, 현재 사용자."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request, Response
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from play.auth import (
    SESSION_COOKIE,
    GoogleOAuth,
    cookie_options,
    guest_for_new_browser,
    session_user,
    start_session,
)
from play.config import Settings
from play.content.errors import ErrorGuide
from play.content.misconceptions import MisconceptionGuide
from play.executor.base import Executor
from play.models import User


@dataclass
class AppState:
    settings: Settings
    engine: Engine
    session_factory: sessionmaker[Session]
    executor: Executor
    error_guides: dict[str, ErrorGuide]
    misconceptions: dict[str, MisconceptionGuide]
    google: GoogleOAuth | None = None


def get_state(request: Request) -> AppState:
    return request.app.state.play


def get_session(state: Annotated[AppState, Depends(get_state)]) -> Iterator[Session]:
    session = state.session_factory()
    try:
        yield session
    finally:
        session.close()


def current_user(
    request: Request,
    response: Response,
    state: Annotated[AppState, Depends(get_state)],
    session: Annotated[Session, Depends(get_session)],
) -> User:
    """세션 쿠키의 사용자(M5). 쿠키가 없거나 맞는 세션이 없으면 이 브라우저의 게스트를 만든다."""
    user = session_user(session, request.cookies.get(SESSION_COOKIE))
    if user is not None:
        return user
    user = guest_for_new_browser(session)
    token = start_session(session, user)
    session.commit()
    response.set_cookie(SESSION_COOKIE, token, **cookie_options(state.settings))
    return user


StateDep = Annotated[AppState, Depends(get_state)]
SessionDep = Annotated[Session, Depends(get_session)]
UserDep = Annotated[User, Depends(current_user)]
