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
DEFAULT_PUBLIC_URL = "http://127.0.0.1:5173"
ENV_FILE = REPO_ROOT / ".env"


def read_env_file(path: Path) -> dict[str, str]:
    """`이름=값` 줄을 읽는다. 빈 줄과 `#` 줄은 건너뛰고 값의 바깥 따옴표를 벗긴다."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        values[name.strip()] = value
    return values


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
    # M5 Google 로그인. 둘 다 있어야 로그인을 켠다
    google_client_id: str | None = None
    google_client_secret: str | None = None
    public_url: str = DEFAULT_PUBLIC_URL

    @property
    def is_prod(self) -> bool:
        return self.env == "prod"

    @property
    def google_enabled(self) -> bool:
        return bool(self.google_client_id and self.google_client_secret)

    @property
    def errors_file(self) -> Path:
        return self.content_dir / "errors.yaml"

    @property
    def misconceptions_file(self) -> Path:
        return self.content_dir / "misconceptions.yaml"


def load_settings() -> Settings:
    # 이미 설정된 환경 변수가 .env보다 앞선다
    env = {**read_env_file(ENV_FILE), **os.environ}
    return Settings(
        env=env.get("PLAY_ENV", "dev"),
        executor=env.get("PLAY_EXECUTOR", "local"),
        content_dir=Path(env.get("PLAY_CONTENT_DIR", REPO_ROOT / "content")),
        max_concurrency=int(env.get("PLAY_MAX_CONCURRENCY", "4")),
        time_limit_sec=float(env.get("PLAY_TIME_LIMIT_SEC", "2")),
        memory_limit_mb=int(env.get("PLAY_MEMORY_LIMIT_MB", "128")),
        database_url=env.get("PLAY_DATABASE_URL", DEFAULT_DATABASE_URL),
        google_client_id=env.get("PLAY_GOOGLE_CLIENT_ID") or None,
        google_client_secret=env.get("PLAY_GOOGLE_CLIENT_SECRET") or None,
        public_url=env.get("PLAY_PUBLIC_URL", DEFAULT_PUBLIC_URL).rstrip("/"),
    )
