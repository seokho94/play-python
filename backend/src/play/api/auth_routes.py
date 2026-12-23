"""계정 API(M5): 현재 사용자, Google 로그인·콜백, 로그아웃."""

import secrets

from fastapi import APIRouter, HTTPException, Query, Request, Response
from fastapi.responses import RedirectResponse

from play.api.deps import SessionDep, StateDep, UserDep
from play.api.schemas import LoginOptions, MeResponse, MeUser
from play.auth import (
    SESSION_COOKIE,
    GoogleError,
    cookie_options,
    end_session,
    find_or_create_member,
    merge_guest,
    pkce_pair,
    safe_next,
    session_user,
    start_session,
)

router = APIRouter()

OAUTH_STATE = "play_oauth_state"
OAUTH_VERIFIER = "play_oauth_verifier"
OAUTH_NEXT = "play_oauth_next"
OAUTH_COOKIES = (OAUTH_STATE, OAUTH_VERIFIER, OAUTH_NEXT)
OAUTH_PATH = "/api/auth"
OAUTH_MAX_AGE = 600
LOGIN_FAILED = "/?login_error=1"


@router.get("/me", response_model=MeResponse)
def me(user: UserDep, app: StateDep) -> MeResponse:
    return MeResponse(
        user=MeUser(
            id=user.id,
            kind="member" if user.kind == "member" else "guest",
            display_name=user.display_name,
            email=user.email,
        ),
        login=LoginOptions(google=app.google is not None),
    )


@router.get("/auth/google/login")
def google_login(app: StateDep, next: str | None = None) -> RedirectResponse:
    if app.google is None:
        raise HTTPException(404, "Google 로그인이 설정되지 않았다")
    state = secrets.token_urlsafe(24)
    verifier, challenge = pkce_pair()
    response = RedirectResponse(app.google.auth_url(state, challenge), status_code=302)
    options = {
        "max_age": OAUTH_MAX_AGE,
        "path": OAUTH_PATH,
        "httponly": True,
        "samesite": "lax",
        "secure": app.settings.env == "prod",
    }
    response.set_cookie(OAUTH_STATE, state, **options)
    response.set_cookie(OAUTH_VERIFIER, verifier, **options)
    response.set_cookie(OAUTH_NEXT, safe_next(next), **options)
    return response


def _finish(response: RedirectResponse) -> RedirectResponse:
    for name in OAUTH_COOKIES:
        response.delete_cookie(name, path=OAUTH_PATH)
    return response


@router.get("/auth/google/callback")
def google_callback(
    request: Request,
    app: StateDep,
    session: SessionDep,
    code: str | None = None,
    state: str | None = Query(None),
    error: str | None = None,
) -> RedirectResponse:
    """Google 동의 뒤 돌아오는 곳. 판정이 없어도 외부 요청이 막히므로 동기 함수로 둔다."""
    google = app.google
    if google is None:
        raise HTTPException(404, "Google 로그인이 설정되지 않았다")
    expected = request.cookies.get(OAUTH_STATE)
    verifier = request.cookies.get(OAUTH_VERIFIER)
    # compare_digest는 ASCII 밖 문자열에서 TypeError를 낸다. 바이트로 비교한다
    state_ok = bool(expected) and secrets.compare_digest(
        (expected or "").encode(), (state or "").encode()
    )
    if error or not code or not verifier or not state_ok:
        return _finish(RedirectResponse(LOGIN_FAILED, status_code=302))
    try:
        tokens = google.exchange(code, verifier)
        access = tokens.get("access_token")
        if not isinstance(access, str):
            raise GoogleError("access_token이 없다")
        info = google.userinfo(access)
    except GoogleError:
        return _finish(RedirectResponse(LOGIN_FAILED, status_code=302))
    sub = info.get("sub")
    if not isinstance(sub, str) or not sub:
        return _finish(RedirectResponse(LOGIN_FAILED, status_code=302))

    member = find_or_create_member(session, sub, info.get("email"), info.get("name"))
    old_token = request.cookies.get(SESSION_COOKIE)
    previous = session_user(session, old_token)
    if previous is not None and previous.kind == "guest":
        merge_guest(session, previous, member)
    end_session(session, old_token)
    token = start_session(session, member)
    session.commit()

    response = RedirectResponse(safe_next(request.cookies.get(OAUTH_NEXT)), status_code=302)
    response.set_cookie(SESSION_COOKIE, token, **cookie_options(app.settings))
    return _finish(response)


@router.post("/auth/logout", status_code=204)
def logout(request: Request, app: StateDep, session: SessionDep) -> Response:
    end_session(session, request.cookies.get(SESSION_COOKIE))
    session.commit()
    response = Response(status_code=204)
    options = cookie_options(app.settings)
    options.pop("max_age")
    response.delete_cookie(SESSION_COOKIE, **options)
    return response
