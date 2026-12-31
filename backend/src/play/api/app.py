"""FastAPI 앱 생성. DB 업그레이드와 동기화는 `play serve`가 앱 생성 전에 한다."""

from fastapi import FastAPI

from play.api.auth_routes import router as auth_router
from play.api.deps import AppState
from play.api.routes import router
from play.auth import make_google
from play.config import Settings, load_settings
from play.content.errors import load_error_guides
from play.content.misconceptions import load_misconceptions
from play.db import make_engine, make_session_factory
from play.executor.factory import create_executor


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    # 운영 모드 + 로컬 실행기면 여기서 멈춘다(FR-EXE-07)
    executor = create_executor(settings)
    engine = make_engine(settings.database_url)
    app = FastAPI(title="play-python", docs_url="/api/docs", openapi_url="/api/openapi.json")
    app.state.play = AppState(
        settings=settings,
        engine=engine,
        session_factory=make_session_factory(engine),
        executor=executor,
        error_guides=load_error_guides(settings.errors_file),
        misconceptions=load_misconceptions(settings.misconceptions_file),
        google=make_google(settings),
    )
    app.include_router(router, prefix="/api")
    app.include_router(auth_router, prefix="/api")
    return app
