"""실행기 설정(AC-17)."""

from dataclasses import replace

import pytest

from play.config import load_settings
from play.executor.base import ExecutorConfigError
from play.executor.factory import create_executor
from play.executor.local import LocalProcessExecutor


def test_운영_모드에서_로컬_실행기_거부(settings):
    with pytest.raises(ExecutorConfigError, match="격리가 아니다"):
        create_executor(replace(settings, env="prod", executor="local"))


def test_컨테이너_실행기는_M6(settings):
    with pytest.raises(ExecutorConfigError, match="M6"):
        create_executor(replace(settings, executor="container"))


def test_개발_모드_기본은_로컬(settings):
    assert isinstance(create_executor(settings), LocalProcessExecutor)


def test_환경_변수_읽기(monkeypatch):
    monkeypatch.setenv("PLAY_ENV", "prod")
    monkeypatch.setenv("PLAY_TIME_LIMIT_SEC", "3.5")
    monkeypatch.setenv("PLAY_MEMORY_LIMIT_MB", "256")
    loaded = load_settings()
    assert loaded.env == "prod"
    assert loaded.time_limit_sec == 3.5
    assert loaded.memory_limit_mb == 256
