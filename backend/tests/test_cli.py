"""`play` 명령(AC-01, AC-22)."""

import json
import time

from typer.testing import CliRunner

from play.cli import app

runner = CliRunner()


def test_도움말에_명령이_보인다():  # AC-01
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "judge" in result.output
    assert "content" in result.output


def test_judge_출력과_종료_코드(content_dir, tmp_path, monkeypatch):  # AC-22
    monkeypatch.setenv("PLAY_ENV", "dev")
    answer = tmp_path / "answer.py"
    answer.write_text('print("Hello, Python!")\n', encoding="utf-8")
    started = time.perf_counter()
    result = runner.invoke(app, ["judge", str(content_dir / "chapters/ch01/s01.yaml"), str(answer)])
    elapsed = time.perf_counter() - started
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["passed"] is True
    assert data["stars"] == 3
    assert elapsed < 1.0


def test_judge_실패해도_종료_코드_0(content_dir, tmp_path):
    answer = tmp_path / "answer.py"
    answer.write_text("print('bye')\n", encoding="utf-8")
    result = runner.invoke(app, ["judge", str(content_dir / "chapters/ch01/s01.yaml"), str(answer)])
    assert result.exit_code == 0
    assert json.loads(result.output)["passed"] is False


def test_judge_스테이지_파일_오류는_종료_코드_2(tmp_path):
    stage = tmp_path / "bad.yaml"
    stage.write_text("type: quiz\n", encoding="utf-8")
    answer = tmp_path / "answer.py"
    answer.write_text("print(1)\n", encoding="utf-8")
    result = runner.invoke(app, ["judge", str(stage), str(answer)])
    assert result.exit_code == 2


def test_judge_운영_모드_로컬_실행기는_종료_코드_2(content_dir, tmp_path, monkeypatch):
    monkeypatch.setenv("PLAY_ENV", "prod")
    answer = tmp_path / "answer.py"
    answer.write_text("print(1)\n", encoding="utf-8")
    result = runner.invoke(app, ["judge", str(content_dir / "chapters/ch01/s01.yaml"), str(answer)])
    assert result.exit_code == 2


def test_content_check(content_dir):  # AC-21
    result = runner.invoke(app, ["content", "check", "--content-dir", str(content_dir)])
    assert result.exit_code == 0, result.output
    assert "스테이지 210개 중 210개 통과" in result.output
    assert "수업 12개 중 12개 통과" in result.output
