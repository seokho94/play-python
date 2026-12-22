"""`play` 명령."""

from pathlib import Path
from typing import Annotated

import typer

from play.config import load_settings
from play.content.check import check_content
from play.content.loader import ContentError, load_stage_file
from play.executor.base import ExecutorConfigError
from play.executor.factory import create_executor
from play.judge.service import judge_stage

app = typer.Typer(no_args_is_help=True, add_completion=False, help="play-python 서버 도구")
content_app = typer.Typer(no_args_is_help=True, help="스테이지 파일 관리")
app.add_typer(content_app, name="content")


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
    report = check_content(content_dir or settings.content_dir, executor, settings)
    for message in report.load_errors:
        typer.echo(f"FAIL {message}")
    for stage in report.stages:
        if stage.ok:
            typer.echo(f"OK   {stage.stage_id}")
        else:
            for problem in stage.problems:
                typer.echo(f"FAIL {stage.stage_id}: {problem}")
    passed = sum(1 for s in report.stages if s.ok)
    typer.echo(f"스테이지 {len(report.stages)}개 중 {passed}개 통과")
    if not report.ok:
        raise typer.Exit(1)


def main() -> None:
    app()
