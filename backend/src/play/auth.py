"""계정과 세션(M5): 세션 쿠키, 브라우저별 게스트, 게스트 진행 이전, Google OAuth."""

import base64
import hashlib
import json
import secrets
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from play.config import Settings
from play.db import utcnow
from play.models import AuthSession, Progress, Submission, User

SESSION_COOKIE = "play_session"
SESSION_DAYS = 30
GUEST_NAME = "게스트"
MEMBER_FALLBACK_NAME = "마법사"

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
HTTP_TIMEOUT_SEC = 10


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_token() -> str:
    return secrets.token_urlsafe(32)


def session_user(session: Session, token: str | None) -> User | None:
    """쿠키 토큰의 사용자. 없거나 만료되었으면 None."""
    if not token:
        return None
    row = session.scalars(
        select(AuthSession).where(AuthSession.token_hash == hash_token(token))
    ).first()
    if row is None or row.expires_at <= utcnow():
        return None
    return session.get(User, row.user_id)


def start_session(session: Session, user: User) -> str:
    """새 세션을 만들고 쿠키에 넣을 토큰을 돌려준다. 커밋은 부르는 쪽이 한다."""
    token = new_token()
    session.add(
        AuthSession(
            token_hash=hash_token(token),
            user_id=user.id,
            expires_at=utcnow() + timedelta(days=SESSION_DAYS),
        )
    )
    return token


def end_session(session: Session, token: str | None) -> None:
    if token:
        session.execute(delete(AuthSession).where(AuthSession.token_hash == hash_token(token)))


SESSION_MAX_AGE = SESSION_DAYS * 24 * 3600


def cookie_options(
    settings: Settings, *, max_age: int | None = SESSION_MAX_AGE, path: str = "/"
) -> dict[str, Any]:
    """세션·OAuth 쿠키 공통 옵션. max_age=None이면 넣지 않는다(쿠키 지우기)."""
    options: dict[str, Any] = {
        "httponly": True,
        "samesite": "lax",
        "secure": settings.is_prod,
        "path": path,
    }
    if max_age is not None:
        options["max_age"] = max_age
    return options


def guest_for_new_browser(session: Session) -> User:
    """쿠키 없는 브라우저의 게스트. M5 이전 로컬 게스트가 남아 있으면 그것을 이어받는다."""
    legacy = session.scalars(
        select(User).where(User.kind == "guest", User.claimable.is_(True)).order_by(User.id)
    ).first()
    if legacy is not None:
        legacy.claimable = False
        return legacy
    guest = User(kind="guest", display_name=GUEST_NAME)
    session.add(guest)
    session.flush()
    return guest


def merge_guest(session: Session, guest: User, member: User) -> None:
    """게스트 진행·제출을 계정으로 옮기고 게스트를 지운다(M5 정의서 4절)."""
    own_rows = session.scalars(select(Progress).where(Progress.user_id == member.id))
    mine = {p.stage_id: p for p in own_rows}
    for theirs in session.scalars(select(Progress).where(Progress.user_id == guest.id)).all():
        own = mine.get(theirs.stage_id)
        if own is None:
            session.add(
                Progress(
                    user_id=member.id,
                    stage_id=theirs.stage_id,
                    cleared=theirs.cleared,
                    best_stars=theirs.best_stars,
                    hints_opened=theirs.hints_opened,
                    draft_code=theirs.draft_code,
                    cleared_at=theirs.cleared_at,
                    updated_at=theirs.updated_at,
                )
            )
        else:
            own.cleared = own.cleared or theirs.cleared
            own.best_stars = max(own.best_stars, theirs.best_stars)
            own.hints_opened = max(own.hints_opened, theirs.hints_opened)
            if theirs.draft_code is not None and (
                own.draft_code is None or theirs.updated_at > own.updated_at
            ):
                own.draft_code = theirs.draft_code
            times = [t for t in (own.cleared_at, theirs.cleared_at) if t is not None]
            own.cleared_at = min(times) if times else None
        session.delete(theirs)
    session.execute(
        update(Submission).where(Submission.user_id == guest.id).values(user_id=member.id)
    )
    session.execute(delete(AuthSession).where(AuthSession.user_id == guest.id))
    session.flush()
    session.delete(guest)


def find_or_create_member(session: Session, sub: str, email: str | None, name: str | None) -> User:
    member = session.scalars(
        select(User).where(User.provider == "google", User.provider_uid == sub)
    ).first()
    display = (name or (email.split("@")[0] if email else "") or MEMBER_FALLBACK_NAME)[:64]
    if member is None:
        member = User(kind="member", provider="google", provider_uid=sub, display_name=display)
        session.add(member)
    else:
        member.display_name = display
    member.email = email
    session.flush()
    return member


def safe_next(path: str | None) -> str:
    """로그인 뒤 돌아갈 경로. 이 사이트 안의 경로만 받는다(열린 리디렉션 방지)."""
    if not path or not path.startswith("/") or path.startswith("//") or "\\" in path:
        return "/"
    return path


# ---- Google OAuth ----


class GoogleError(Exception):
    """Google 요청 실패."""


def pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode()).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
    return verifier, challenge


@dataclass
class GoogleOAuth:
    """표준 라이브러리로 Google에 요청한다. 시험에서는 같은 메서드를 가진 가짜로 바꾼다."""

    client_id: str
    client_secret: str
    redirect_uri: str

    def auth_url(self, state: str, challenge: str) -> str:
        query = urllib.parse.urlencode(
            {
                "client_id": self.client_id,
                "redirect_uri": self.redirect_uri,
                "response_type": "code",
                "scope": "openid email profile",
                "state": state,
                "code_challenge": challenge,
                "code_challenge_method": "S256",
                "prompt": "select_account",
            }
        )
        return f"{GOOGLE_AUTH_URL}?{query}"

    def exchange(self, code: str, verifier: str) -> dict[str, Any]:
        body = urllib.parse.urlencode(
            {
                "code": code,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "redirect_uri": self.redirect_uri,
                "grant_type": "authorization_code",
                "code_verifier": verifier,
            }
        ).encode()
        request = urllib.request.Request(GOOGLE_TOKEN_URL, data=body, method="POST")
        request.add_header("Content-Type", "application/x-www-form-urlencoded")
        return self._json(request)

    def userinfo(self, access_token: str) -> dict[str, Any]:
        request = urllib.request.Request(GOOGLE_USERINFO_URL)
        request.add_header("Authorization", f"Bearer {access_token}")
        return self._json(request)

    @staticmethod
    def _json(request: urllib.request.Request) -> dict[str, Any]:
        try:
            with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT_SEC) as response:
                data = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise GoogleError(str(exc)) from exc
        if not isinstance(data, dict):
            raise GoogleError("응답 형식이 맞지 않다")
        return data


def make_google(settings: Settings) -> GoogleOAuth | None:
    if not settings.google_enabled:
        return None
    assert settings.google_client_id and settings.google_client_secret
    return GoogleOAuth(
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        redirect_uri=f"{settings.public_url}/api/auth/google/callback",
    )
