"""환경 변수 설정. 아무것도 설정하지 않아도 개발 기본값으로 동작한다."""

import os
from dataclasses import dataclass
from pathlib import Path

# backend/src/play/config.py → 저장소 루트
REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
DEFAULT_DATABASE_URL = f"sqlite:///{(REPO_ROOT / 'var' / 'play.db').as_posix()}"

STDOUT_LIMIT_BYTES = 64 * 1024
STDERR_LIMIT_BYTES = 16 * 1024
CODE_LIMIT_BYTES = 10 * 1024


@dataclass(frozen=True)
class Settings:
    env: str = "dev"
    executor: str = "local"
    content_dir: Path = REPO_ROOT / "content"
    runs_dir: Path = REPO_ROOT / "var" / "runs"
    max_concurrency: int = 4
    time_limit_sec: float = 2.0
    memory_limit_mb: int = 128
    stdout_limit_bytes: int = STDOUT_LIMIT_BYTES
    stderr_limit_bytes: int = STDERR_LIMIT_BYTES
    database_url: str = DEFAULT_DATABASE_URL

    @property
    def errors_file(self) -> Path:
        return self.content_dir / "errors.yaml"


def load_settings() -> Settings:
    env = os.environ
    return Settings(
        env=env.get("PLAY_ENV", "dev"),
        executor=env.get("PLAY_EXECUTOR", "local"),
        content_dir=Path(env.get("PLAY_CONTENT_DIR", REPO_ROOT / "content")),
        max_concurrency=int(env.get("PLAY_MAX_CONCURRENCY", "4")),
        time_limit_sec=float(env.get("PLAY_TIME_LIMIT_SEC", "2")),
        memory_limit_mb=int(env.get("PLAY_MEMORY_LIMIT_MB", "128")),
        database_url=env.get("PLAY_DATABASE_URL", DEFAULT_DATABASE_URL),
    )
