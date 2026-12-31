"""`play` 명령."""

from pathlib import Path
from typing import Annotated

import typer

from play.config import load_settings
from play.content.check import check_content
from play.content.errors import load_error_guides
from play.content.loader import ContentError, load_stage_file
from play.content.misconceptions import load_misconceptions
from play.executor.base import ExecutorConfigError
from play.executor.factory import create_executor
from play.judge.service import judge_stage

app = typer.Typer(no_args_is_help=True, add_completion=False, help="play-python 서버 도구")
content_app = typer.Typer(no_args_is_help=True, help="스테이지 파일 관리")
db_app = typer.Typer(no_args_is_help=True, help="DB 관리")
app.add_typer(content_app, name="content")
app.add_typer(db_app, name="db")


@app.callback()
def _root() -> None:
    """play-python 서버 도구."""


def _executor(settings):
    try:
        return create_executor(settings)
    except ExecutorConfigError as exc:
        typer.echo(f"오류: {exc}", err=True)
        raise typer.Exit(2) from exc


@app.command()
def judge(
    stage_file: Annotated[Path, typer.Argument(help="스테이지 YAML 파일")],
    answer_file: Annotated[Path, typer.Argument(help="답안 Python 파일")],
    hints: Annotated[int, typer.Option(help="연 힌트 수(별점 계산용)")] = 0,
) -> None:
    """스테이지 하나를 답안으로 판정하고 결과 JSON을 출력한다."""
    settings = load_settings()
    try:
        loaded = load_stage_file(stage_file)
    except ContentError as exc:
        for message in exc.messages:
            typer.echo(message, err=True)
        raise typer.Exit(2) from exc
    try:
        code = answer_file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        typer.echo(f"{answer_file}: 답안 파일을 읽을 수 없다({exc})", err=True)
        raise typer.Exit(2) from exc
    executor = _executor(settings)
    result = judge_stage(loaded.stage, code, executor, settings, hints_opened=hints)
    typer.echo(result.model_dump_json(indent=2))


@content_app.command("check")
def content_check(
    content_dir: Annotated[
        Path | None, typer.Option(help="스테이지 폴더(기본: PLAY_CONTENT_DIR 또는 content)")
    ] = None,
) -> None:
    """모든 스테이지의 스키마, 모범 답안, 시작 코드를 검사한다."""
    settings = load_settings()
    executor = _executor(settings)
    directory = content_dir or settings.content_dir
    report = check_content(directory, executor, settings)
    for path, loader in (
        (directory / "errors.yaml", load_error_guides),
        (directory / "misconceptions.yaml", load_misconceptions),
    ):
        try:
            loader(path)
        except ContentError as exc:
            report.load_errors.extend(exc.messages)
    for message in report.load_errors:
        typer.echo(f"FAIL {message}")
    for stage in report.stages:
        if stage.ok:
            typer.echo(f"OK   {stage.stage_id}")
        else:
            for problem in stage.problems:
                typer.echo(f"FAIL {stage.stage_id}: {problem}")
    for lesson in report.lessons:
        if lesson.ok:
            typer.echo(f"OK   {lesson.stage_id}")
        else:
            for problem in lesson.problems:
                typer.echo(f"FAIL {lesson.stage_id}: {problem}")
    passed = sum(1 for s in report.stages if s.ok)
    typer.echo(f"스테이지 {len(report.stages)}개 중 {passed}개 통과")
    if report.lessons:
        lessons_ok = sum(1 for lesson in report.lessons if lesson.ok)
        typer.echo(f"수업 {len(report.lessons)}개 중 {lessons_ok}개 통과")
    if not report.ok:
        raise typer.Exit(1)


def _sync(settings) -> None:
    from play.content.sync import sync_content
    from play.db import make_engine, make_session_factory

    engine = make_engine(settings.database_url)
    try:
        with make_session_factory(engine)() as session:
            report = sync_content(session, settings.content_dir)
    except ContentError as exc:
        for message in exc.messages:
            typer.echo(f"FAIL {message}", err=True)
        typer.echo("동기화하지 않았다(DB 변경 없음)", err=True)
        raise typer.Exit(1) from exc
    finally:
        engine.dispose()
    typer.echo(f"동기화: {report.summary()}")


@db_app.command("upgrade")
def db_upgrade() -> None:
    """DB 스키마를 최신 마이그레이션으로 올린다."""
    from play.db import upgrade_db

    upgrade_db(load_settings().database_url)
    typer.echo("DB 업그레이드 완료")


@content_app.command("sync")
def content_sync() -> None:
    """스테이지 파일을 DB에 반영한다."""
    _sync(load_settings())


@app.command()
def serve(port: Annotated[int, typer.Option(help="포트")] = 8000) -> None:
    """API 서버를 127.0.0.1에서 연다. 개발 모드는 DB 업그레이드와 동기화를 먼저 한다."""
    import logging

    import uvicorn

    from play.api.app import create_app
    from play.db import upgrade_db

    settings = load_settings()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    if settings.env == "dev":
        upgrade_db(settings.database_url)
        _sync(settings)
    try:
        api = create_app(settings)
    except (ExecutorConfigError, ContentError) as exc:
        typer.echo(f"오류: {exc}", err=True)
        raise typer.Exit(2) from exc
    # 개발 모드는 127.0.0.1 고정(NFR-13)
    uvicorn.run(api, host="127.0.0.1", port=port)


def main() -> None:
    app()
