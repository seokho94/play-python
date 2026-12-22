"""설정으로 실행기 구현을 고른다(FR-EXE-07)."""

from play.config import Settings
from play.executor.base import Executor, ExecutorConfigError


def create_executor(settings: Settings) -> Executor:
    if settings.executor == "local":
        if settings.env == "prod":
            raise ExecutorConfigError(
                "운영 모드(PLAY_ENV=prod)에서는 로컬 프로세스 실행기를 쓸 수 없다. "
                "로컬 실행기는 격리가 아니다."
            )
        from play.executor.local import LocalProcessExecutor

        return LocalProcessExecutor(settings)
    if settings.executor == "container":
        raise ExecutorConfigError("컨테이너 실행기는 M6에서 지원한다.")
    raise ExecutorConfigError(f"알 수 없는 실행기: {settings.executor}")
