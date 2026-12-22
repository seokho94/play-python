"""스테이지 파일 읽기·검증(AC-20, AC-21)."""

import shutil
from pathlib import Path

import pytest

from play.content.check import check_content
from play.content.loader import ContentError, load_stage_file, stage_id_for

GOOD_STAGE = """\
type: quiz
title: 시험
goal: 1을 출력하라
concept: 개념
starter_code: ""
checks:
  - id: out
    kind: output
    expected: "1"
hints: [힌트]
solution: print(1)
"""


def _write_content(root: Path, stages: dict[str, str]) -> Path:
    chapter = root / "chapters" / "ch01"
    chapter.mkdir(parents=True)
    (chapter / "chapter.yaml").write_text("title: 시험\nintro: 소개\n", encoding="utf-8")
    for name, text in stages.items():
        (chapter / f"{name}.yaml").write_text(text, encoding="utf-8")
    return root


def test_예시_스테이지_검사_통과(content_dir, executor, settings):  # AC-21
    report = check_content(content_dir, executor, settings)
    assert report.ok, [(s.stage_id, s.problems) for s in report.stages] + report.load_errors
    assert [s.stage_id for s in report.stages] == ["ch01-s01", "ch01-s02", "ch01-s03"]


def test_필드가_빠지면_파일과_필드_경로를_알린다(tmp_path):  # AC-20
    text = GOOD_STAGE.replace('    expected: "1"\n', "")
    path = tmp_path / "s01.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ContentError) as info:
        load_stage_file(path)
    assert info.value.messages == [f"{path}: checks.0.expected: 필수 필드"]


@pytest.mark.parametrize(
    ("replace", "message"),
    [
        (("kind: output", "kind: outptu"), "kind 값이"),
        (("type: quiz", "type: grid"), "M3에서 지원"),
        (("hints: [힌트]", "hints: []"), "hints: 항목이 부족하다"),
        (("title: 시험", "title: 시험\nunknown: 1"), "unknown: 정의되지 않은 필드"),
    ],
)
def test_스키마_오류_메시지(tmp_path, replace, message):
    path = tmp_path / "s01.yaml"
    path.write_text(GOOD_STAGE.replace(*replace), encoding="utf-8")
    with pytest.raises(ContentError) as info:
        load_stage_file(path)
    assert any(message in m for m in info.value.messages), info.value.messages


def test_중복_id와_알_수_없는_코드_조건(tmp_path):
    text = GOOD_STAGE.replace(
        "hints:",
        "  - id: out\n    kind: code\n    require: [goto]\nhints:",
    )
    path = tmp_path / "s01.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ContentError) as info:
        load_stage_file(path)
    joined = "\n".join(info.value.messages)
    assert "알 수 없는 코드 조건 이름: goto" in joined


def test_모범_답안이_틀리면_검사_실패(tmp_path, executor, settings):  # AC-21
    root = _write_content(tmp_path / "content", {"s01": GOOD_STAGE.replace("print(1)", "print(2)")})
    report = check_content(root, executor, settings)
    assert not report.ok
    assert "모범 답안 별점 0개" in report.stages[0].problems[0]


def test_시작_코드가_통과하면_검사_실패(tmp_path, executor, settings):
    text = GOOD_STAGE.replace('starter_code: ""', "starter_code: print(1)")
    report = check_content(_write_content(tmp_path / "content", {"s01": text}), executor, settings)
    assert report.stages[0].problems == ["시작 코드가 판정을 통과한다"]


def test_YAML_형식_오류(tmp_path, executor, settings):
    root = _write_content(tmp_path / "content", {"s01": "type: [quiz\n"})
    report = check_content(root, executor, settings)
    assert report.load_errors and "YAML 형식 오류" in report.load_errors[0]


def test_스테이지_ID(tmp_path, content_dir):
    assert stage_id_for(content_dir / "chapters" / "ch01" / "s02.yaml") == "ch01-s02"
    assert stage_id_for(tmp_path / "s09.yaml") == "s09"


def test_예시_파일은_저장소에_있다(content_dir, tmp_path):
    # 예시 스테이지를 복사해도 같은 결과가 나와야 한다(경로 의존 없음)
    copied = tmp_path / "content"
    shutil.copytree(content_dir, copied)
    assert (copied / "chapters" / "ch01" / "s01.yaml").exists()
