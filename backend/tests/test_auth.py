"""M5 계정: 브라우저별 게스트, Google 로그인(가짜 Google), 진행 이전, 로그아웃, 제출 기록."""

import base64
import hashlib
import urllib.parse
from dataclasses import replace
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from play.auth import (
    SESSION_COOKIE,
    GoogleError,
    GoogleOAuth,
    hash_token,
    merge_guest,
    safe_next,
)
from play.config import Settings, load_settings, read_env_file
from play.db import utcnow
from play.models import AuthSession, Progress, Submission, User

SOLUTION_A = {"code": "print(1)"}
SOLUTION_B = {
    "code": (
        "def double(n):\n    return n * 2\nsecret = 'SECRET_VALUE_42'\nprint('HIDDEN_OUTPUT_77')\n"
    )
}


class FakeGoogle:
    """GoogleOAuth와 같은 메서드. code 값으로 돌려줄 사용자를 고른다."""

    def __init__(self) -> None:
        self.users = {
            "code-luna": {"sub": "g-luna", "email": "luna@example.com", "name": "루나"},
            "code-kai": {"sub": "g-kai", "email": "kai@example.com", "name": "카이"},
        }
        self.verifiers: list[str] = []

    def auth_url(self, state: str, challenge: str) -> str:
        query = urllib.parse.urlencode({"state": state, "code_challenge": challenge})
        return f"https://accounts.example/auth?{query}"

    def exchange(self, code: str, verifier: str) -> dict:
        self.verifiers.append(verifier)
        if code == "code-broken":
            raise GoogleError("교환 실패")
        return {"access_token": f"at:{code}"}

    def userinfo(self, access_token: str) -> dict:
        return self.users[access_token.removeprefix("at:")]


@pytest.fixture
def google_app(m2_settings: Settings, db_session):
    from play.api.app import create_app

    settings = replace(m2_settings, google_client_id="cid", google_client_secret="secret")
    app = create_app(settings)
    fake = FakeGoogle()
    app.state.play.google = fake
    yield app, fake
    app.state.play.engine.dispose()


def browser(app) -> TestClient:
    """쿠키 저장소가 따로인 브라우저 하나."""
    return TestClient(app, follow_redirects=False)


def login(client: TestClient, code: str, next_path: str = "/") -> str:
    start = client.get("/api/auth/google/login", params={"next": next_path})
    assert start.status_code == 302
    state = urllib.parse.parse_qs(urllib.parse.urlparse(start.headers["location"]).query)["state"][
        0
    ]
    done = client.get("/api/auth/google/callback", params={"code": code, "state": state})
    assert done.status_code == 302
    return done.headers["location"]


def me(client: TestClient) -> dict:
    return client.get("/api/me").json()["user"]


def total_stars(client: TestClient) -> int:
    return client.get("/api/chapters").json()["total_stars"]


def submit(client: TestClient, stage_id: str, body: dict) -> dict:
    response = client.post(f"/api/stages/{stage_id}/submissions", json=body)
    assert response.status_code == 200, response.text
    return response.json()


# ---- 게스트 ----


def test_쿠키_없는_브라우저는_서로_다른_게스트(google_app):  # AC-01
    app, _ = google_app
    a, b = browser(app), browser(app)
    submit(a, "ch01-s01", SOLUTION_A)
    assert me(a)["id"] != me(b)["id"]
    assert me(a)["kind"] == "guest"
    assert total_stars(a) == 3
    assert total_stars(b) == 0
    cookie = a.cookies.get(SESSION_COOKIE)
    assert cookie and len(cookie) >= 40


def test_DB에는_토큰_해시만_저장한다(google_app, db_session):
    app, _ = google_app
    a = browser(app)
    me(a)
    token = a.cookies.get(SESSION_COOKIE)
    rows = db_session.scalars(select(AuthSession)).all()
    assert [r.token_hash for r in rows] == [hash_token(token)]
    assert token not in {r.token_hash for r in rows}


def test_M5_이전_게스트는_첫_브라우저가_이어받는다(google_app, db_session):  # AC-02
    legacy = User(kind="guest", display_name="게스트", claimable=True)
    db_session.add(legacy)
    db_session.commit()
    app, _ = google_app
    a, b = browser(app), browser(app)
    assert me(a)["id"] == legacy.id
    assert me(b)["id"] != legacy.id
    db_session.refresh(legacy)
    assert legacy.claimable is False


def test_마이그레이션은_진행이_있는_기존_게스트를_이어받기_가능으로_표시한다(tmp_path):
    """진행·제출이 users를 참조하는 실제 DB 모양에서 올린다(표 다시 만들기 금지)."""
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import text

    from play.config import BACKEND_DIR

    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "0001")
    from play.db import make_engine

    engine = make_engine(url)  # 앱과 같이 외래 키 검사를 켠다
    now = "'2026-12-22 00:00:00'"
    with engine.begin() as conn:
        for sql in (
            f"INSERT INTO users (kind, display_name, created_at) VALUES ('guest', '게스트', {now})",
            "INSERT INTO chapters (id, position, data, version, active) "
            "VALUES ('ch01', 1, '{}', 'v', 1)",
            "INSERT INTO stages (id, chapter_id, position, type, data, version, active, "
            f"updated_at) VALUES ('ch01-s01', 'ch01', 1, 'quiz', '{{}}', 'v', 1, {now})",
            "INSERT INTO progress (user_id, stage_id, cleared, best_stars, hints_opened, "
            f"updated_at) VALUES (1, 'ch01-s01', 1, 3, 0, {now})",
            "INSERT INTO submissions (user_id, stage_id, stage_version, code, status, passed, "
            f"stars, result, duration_ms, created_at) VALUES (1, 'ch01-s01', 'v', 'x', 'ok', "
            f"1, 3, '{{}}', 1, {now})",
        ):
            conn.execute(text(sql))
    command.upgrade(config, "head")
    with engine.connect() as conn:
        assert conn.execute(text("SELECT claimable FROM users")).scalar_one() == 1
        assert conn.execute(text("SELECT best_stars FROM progress")).scalar_one() == 3
        assert conn.execute(text("SELECT count(*) FROM submissions")).scalar_one() == 1
    engine.dispose()


def test_만료된_세션은_새_게스트(google_app, db_session):
    app, _ = google_app
    a = browser(app)
    first = me(a)["id"]
    for row in db_session.scalars(select(AuthSession)):
        row.expires_at = utcnow() - timedelta(seconds=1)
    db_session.commit()
    assert me(a)["id"] != first


# ---- Google 로그인 ----


def test_로그인_시작은_state와_PKCE_쿠키를_두고_Google로_보낸다(google_app):  # AC-03
    app, _ = google_app
    a = browser(app)
    start = a.get("/api/auth/google/login", params={"next": "/stages/ch01-s02"})
    assert start.status_code == 302
    assert start.headers["location"].startswith("https://accounts.example/auth?")
    cookies = start.headers.get_list("set-cookie")
    for name in ("play_oauth_state", "play_oauth_verifier", "play_oauth_next"):
        cookie = next(c for c in cookies if c.startswith(f"{name}="))
        assert "HttpOnly" in cookie and "Path=/api/auth" in cookie and "Max-Age=600" in cookie


def test_Google_인증_주소에_필요한_값이_있다():  # AC-03
    google = GoogleOAuth("cid", "secret", "http://127.0.0.1:5173/api/auth/google/callback")
    verifier = "v" * 64
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=")
    url = google.auth_url("st", challenge.decode())
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    assert url.startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    assert query["client_id"] == ["cid"]
    assert query["redirect_uri"] == ["http://127.0.0.1:5173/api/auth/google/callback"]
    assert query["response_type"] == ["code"]
    assert query["scope"] == ["openid email profile"]
    assert query["code_challenge_method"] == ["S256"]
    assert query["code_challenge"] == [challenge.decode()]
    assert "secret" not in url


@pytest.mark.parametrize(
    "params",
    [
        {"code": "code-luna", "state": "다른 값"},
        {"error": "access_denied", "state": "{state}"},
        {"code": "code-broken", "state": "{state}"},
    ],
    ids=["state 불일치", "Google 오류", "교환 실패"],
)
def test_콜백_실패는_세션을_바꾸지_않는다(google_app, params):  # AC-04
    app, _ = google_app
    a = browser(app)
    guest_id = me(a)["id"]
    start = a.get("/api/auth/google/login")
    state = urllib.parse.parse_qs(urllib.parse.urlparse(start.headers["location"]).query)["state"][
        0
    ]
    filled = {k: v.replace("{state}", state) for k, v in params.items()}
    done = a.get("/api/auth/google/callback", params=filled)
    assert done.status_code == 302
    assert done.headers["location"] == "/?login_error=1"
    user = me(a)
    assert (user["id"], user["kind"]) == (guest_id, "guest")


def test_로그인하면_게스트_진행과_제출이_계정으로_옮겨진다(google_app, db_session):  # AC-05
    app, fake = google_app
    a = browser(app)
    guest_id = me(a)["id"]
    submit(a, "ch01-s01", SOLUTION_A)
    old_token = a.cookies.get(SESSION_COOKIE)

    assert login(a, "code-luna", "/stages/ch01-s02") == "/stages/ch01-s02"
    user = me(a)
    assert user["kind"] == "member"
    assert (user["display_name"], user["email"]) == ("루나", "luna@example.com")
    assert a.cookies.get(SESSION_COOKIE) != old_token
    assert total_stars(a) == 3
    history = a.get("/api/stages/ch01-s01/submissions").json()["submissions"]
    assert len(history) == 1 and history[0]["code"] == "print(1)"
    assert db_session.get(User, guest_id) is None
    assert fake.verifiers and len(fake.verifiers[0]) >= 43


@pytest.mark.parametrize("target", ["https://evil.example/", "//evil.example", "/\\evil", ""])
def test_next가_바깥_주소면_첫_화면으로(google_app, target):  # AC-05
    app, _ = google_app
    assert login(browser(app), "code-luna", target) == "/"
    assert safe_next(target) == "/"


def test_다른_브라우저에서_같은_계정으로_이어진다(google_app):  # AC-06
    app, _ = google_app
    a, b = browser(app), browser(app)
    submit(a, "ch01-s01", SOLUTION_A)
    login(a, "code-luna")
    login(b, "code-luna")
    assert me(a)["id"] == me(b)["id"]
    assert total_stars(b) == 3
    # 다른 계정은 따로다
    c = browser(app)
    login(c, "code-kai")
    assert total_stars(c) == 0


def test_로그아웃하면_다음_요청은_새_게스트(google_app, db_session):  # AC-07
    app, _ = google_app
    a = browser(app)
    login(a, "code-luna")
    member_id = me(a)["id"]
    token = a.cookies.get(SESSION_COOKIE)
    response = a.post("/api/auth/logout")
    assert response.status_code == 204
    assert f'{SESSION_COOKIE}=""' in response.headers["set-cookie"]
    assert (
        db_session.scalars(
            select(AuthSession).where(AuthSession.token_hash == hash_token(token))
        ).first()
        is None
    )
    after = me(a)
    assert after["kind"] == "guest" and after["id"] != member_id


def test_Google_설정이_없으면_로그인을_끈다(client):  # AC-08
    assert client.get("/api/me").json()["login"] == {"google": False}
    assert client.get("/api/auth/google/login", follow_redirects=False).status_code == 404
    assert client.get("/api/auth/google/callback", follow_redirects=False).status_code == 404


def test_Google_설정이_있으면_me에_표시한다(google_app):
    app, _ = google_app
    assert browser(app).get("/api/me").json()["login"] == {"google": True}


# ---- 진행 이전 규칙 ----


def test_둘_다_진행이_있으면_스테이지별로_합친다(db_session):  # M5 정의서 4절
    t0 = utcnow()
    guest = User(kind="guest", display_name="게스트")
    member = User(kind="member", display_name="루나", provider="google", provider_uid="g1")
    db_session.add_all([guest, member])
    db_session.flush()
    db_session.add_all(
        [
            Progress(
                user_id=member.id,
                stage_id="ch01-s01",
                cleared=True,
                best_stars=1,
                hints_opened=0,
                draft_code="old",
                cleared_at=t0,
                updated_at=t0,
            ),
            Progress(
                user_id=guest.id,
                stage_id="ch01-s01",
                cleared=True,
                best_stars=3,
                hints_opened=2,
                draft_code="new",
                cleared_at=t0 + timedelta(hours=1),
                updated_at=t0 + timedelta(hours=1),
            ),
            Progress(
                user_id=guest.id,
                stage_id="ch01-s02",
                cleared=False,
                best_stars=0,
                hints_opened=1,
                draft_code="draft",
                updated_at=t0,
            ),
        ]
    )
    db_session.commit()
    merge_guest(db_session, guest, member)
    db_session.commit()
    rows = {
        p.stage_id: p
        for p in db_session.scalars(select(Progress).where(Progress.user_id == member.id))
    }
    s1, s2 = rows["ch01-s01"], rows["ch01-s02"]
    assert (s1.cleared, s1.best_stars, s1.hints_opened, s1.draft_code) == (True, 3, 2, "new")
    assert s1.cleared_at == t0
    assert (s2.cleared, s2.hints_opened, s2.draft_code) == (False, 1, "draft")
    assert db_session.scalars(select(Progress).where(Progress.user_id == guest.id)).all() == []


# ---- 제출 기록 ----


def test_제출_기록은_최신순_20개이고_내_것만_보인다(google_app):  # AC-09
    app, _ = google_app
    a, b = browser(app), browser(app)
    submit(a, "ch01-s01", SOLUTION_A)
    for i in range(21):
        a.post("/api/stages/ch01-s02/submissions", json={"code": f"x = {i}"})
    submit(a, "ch01-s02", SOLUTION_B)
    history = a.get("/api/stages/ch01-s02/submissions").json()["submissions"]
    assert len(history) == 20
    assert history[0]["code"] == SOLUTION_B["code"] and history[0]["passed"] is True
    assert history[0]["stars"] >= 1
    assert [h["id"] for h in history] == sorted((h["id"] for h in history), reverse=True)
    assert b.get("/api/stages/ch01-s01/submissions").json() == {"submissions": []}
    assert b.get("/api/stages/ch01-s02/submissions").status_code == 403


def test_제출_기록은_DB_제출과_같다(google_app, db_session):
    app, _ = google_app
    a = browser(app)
    submit(a, "ch01-s01", SOLUTION_A)
    row = db_session.scalars(select(Submission)).one()
    record = a.get("/api/stages/ch01-s01/submissions").json()["submissions"][0]
    assert (record["id"], record["status"], record["stars"]) == (row.id, row.status, row.stars)


# ---- 설정 ----


def test_env_파일을_읽는다(tmp_path):
    path = tmp_path / ".env"
    path.write_text(
        "# 주석\n\nPLAY_GOOGLE_CLIENT_ID=abc\nPLAY_GOOGLE_CLIENT_SECRET='s=1'\nBROKEN\n",
        encoding="utf-8",
    )
    assert read_env_file(path) == {
        "PLAY_GOOGLE_CLIENT_ID": "abc",
        "PLAY_GOOGLE_CLIENT_SECRET": "s=1",
    }
    assert read_env_file(tmp_path / "없음") == {}


def test_환경_변수가_env_파일보다_앞선다(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    path.write_text(
        "PLAY_GOOGLE_CLIENT_ID=file\nPLAY_GOOGLE_CLIENT_SECRET=file-secret\n"
        "PLAY_PUBLIC_URL=http://localhost:5173/\n",
        encoding="utf-8",
    )
    monkeypatch.setattr("play.config.ENV_FILE", path)
    monkeypatch.setenv("PLAY_GOOGLE_CLIENT_ID", "env")
    monkeypatch.delenv("PLAY_GOOGLE_CLIENT_SECRET", raising=False)
    monkeypatch.delenv("PLAY_PUBLIC_URL", raising=False)
    settings = load_settings()
    assert settings.google_client_id == "env"
    assert settings.google_client_secret == "file-secret"
    assert settings.public_url == "http://localhost:5173"
    assert settings.google_enabled
