from dataclasses import replace
from pathlib import Path

import pytest

from play.config import REPO_ROOT, Settings
from play.content.schema import Stage
from play.executor.base import ExecJob, ExecLimits
from play.executor.local import LocalProcessExecutor

TIME_LIMIT = 1.0


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return replace(Settings(), runs_dir=tmp_path / "runs", time_limit_sec=TIME_LIMIT)


@pytest.fixture
def executor(settings: Settings) -> LocalProcessExecutor:
    return LocalProcessExecutor(settings)


@pytest.fixture
def make_job(settings: Settings):
    def factory(code: str, **fields) -> ExecJob:
        limits = ExecLimits(
            time_sec=settings.time_limit_sec,
            memory_mb=settings.memory_limit_mb,
            stdout_bytes=settings.stdout_limit_bytes,
            stderr_bytes=settings.stderr_limit_bytes,
        )
        return ExecJob(code=code, limits=limits, **fields)

    return factory


@pytest.fixture
def content_dir() -> Path:
    return REPO_ROOT / "content"


def make_stage(checks: list[dict], **fields) -> Stage:
    data = {
        "type": "quiz",
        "title": "시험",
        "goal": "목표",
        "concept": "개념",
        "starter_code": "",
        "checks": checks,
        "hints": ["힌트"],
        "solution": "",
    }
    data.update(fields)
    return Stage.model_validate(data)
