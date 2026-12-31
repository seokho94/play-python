import shutil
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


# ---- M2: DB·API 시험용 ----

STAGE_A = """\
type: quiz
title: 출력
goal: 1을 출력하라
concept: 개념
starter_code: ""
checks:
  - id: out
    kind: output
    expected: "1"
hints: [첫 힌트, 둘째 힌트]
solution: print(1)
"""

STAGE_B = """\
type: quiz
title: 함수
goal: double을 만들어라
concept: 개념
starter_code: "def double(n):\\n    pass\\n"
checks:
  - id: f
    kind: function
    name: double
    cases:
      - {args: [2], expected: 4}
      - {args: [31337], expected: 62674, hidden: true}
  - id: v
    kind: variable
    name: secret
    expected: SECRET_VALUE_42
  - id: hidden-out
    kind: output
    expected: HIDDEN_OUTPUT_77
    show_expected: false
hints: [힌트 B]
solution: |
  def double(n):
      return n * 2
  secret = 'SECRET_VALUE_42'
  print('HIDDEN_OUTPUT_77')
"""

STAGE_C = STAGE_A.replace("title: 출력", "title: 둘째 챕터")

STAGE_GRID = """\
type: grid
title: 격자
goal: 출구로
concept: 개념
starter_code: ""
grid:
  map: |
    #####
    #S.E#
    #####
  dir: E
  max_actions: 10
checks:
  - id: exit
    kind: game
    goal: reach_exit
hints: [힌트]
solution: "move()\\nmove()\\n"
"""


def write_test_content(root: Path) -> Path:
    """챕터 2개(ch01: 스테이지 2개, ch02: 문제 풀이형 1개 + 캐릭터 조작형 1개)와 errors.yaml."""
    for chapter, stages in {
        "ch01": {"s01": STAGE_A, "s02": STAGE_B},
        "ch02": {"s01": STAGE_C, "s02": STAGE_GRID},
    }.items():
        folder = root / "chapters" / chapter
        folder.mkdir(parents=True)
        (folder / "chapter.yaml").write_text(
            f"title: {chapter} 제목\nintro: 소개\n", encoding="utf-8"
        )
        for name, text in stages.items():
            (folder / f"{name}.yaml").write_text(text, encoding="utf-8")
    shutil.copyfile(REPO_ROOT / "content" / "errors.yaml", root / "errors.yaml")
    shutil.copyfile(REPO_ROOT / "content" / "misconceptions.yaml", root / "misconceptions.yaml")
    return root


@pytest.fixture
def m2_settings(settings: Settings, tmp_path: Path) -> Settings:
    content = write_test_content(tmp_path / "content")
    db_url = f"sqlite:///{(tmp_path / 'play.db').as_posix()}"
    return replace(settings, content_dir=content, database_url=db_url)


@pytest.fixture
def db_session(m2_settings: Settings):
    from play.content.sync import sync_content
    from play.db import make_engine, make_session_factory, upgrade_db

    upgrade_db(m2_settings.database_url)
    engine = make_engine(m2_settings.database_url)
    session = make_session_factory(engine)()
    sync_content(session, m2_settings.content_dir)
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def client(m2_settings: Settings, db_session):
    from fastapi.testclient import TestClient

    from play.api.app import create_app

    app = create_app(m2_settings)
    with TestClient(app) as test_client:
        yield test_client
    app.state.play.engine.dispose()
