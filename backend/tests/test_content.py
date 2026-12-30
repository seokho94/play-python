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
    problems = [(s.stage_id, s.problems) for s in report.stages + report.lessons if not s.ok]
    assert report.ok, problems + report.load_errors
    # 학교 챕터 12개 x 스테이지 10개, 던전 층 6개 x 방 5개(M15)
    # M21·M22: 끼워 넣은 스테이지(s{nn}a)는 s{nn} 바로 뒤에 온다
    inserted = {
        1: [1, 4, 5, 6, 8],
        2: [1, 3, 4, 6, 7],
        3: [1, 2, 3, 5, 6],
        4: [2, 3, 4, 5, 6],
        5: [1, 2, 3, 5, 7],
        6: [1, 2, 3, 4, 8],
        7: [1, 2, 4, 5, 7],
        8: [1, 2, 3, 6, 7],
        9: [1, 2, 3, 5, 9],
        10: [1, 2, 3, 6, 7],
        11: [1, 2, 4, 5, 7],
        12: [1, 2, 3, 6, 7],
    }
    expected = []
    for c in range(1, 13):
        for s in range(1, 11):
            expected.append(f"ch{c:02d}-s{s:02d}")
            if s in inserted.get(c, []):
                expected.append(f"ch{c:02d}-s{s:02d}a")
    expected += [f"dg{f:02d}-r{r:02d}" for f in range(1, 7) for r in range(1, 6)]
    assert [s.stage_id for s in report.stages] == expected
    lessons = [f"ch{c:02d} 수업" for c in range(1, 13)]
    assert [lesson.stage_id for lesson in report.lessons] == lessons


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
        (("type: quiz", "type: grid"), "grid 유형은 grid 필드가 있어야 한다"),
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


GRID_STAGE = """\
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


def _grid_errors(tmp_path, text: str) -> list[str]:
    path = tmp_path / "g.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ContentError) as info:
        load_stage_file(path)
    return info.value.messages


def test_grid_스테이지_읽기(tmp_path):
    path = tmp_path / "g.yaml"
    path.write_text(GRID_STAGE, encoding="utf-8")
    assert load_stage_file(path).stage.grid.max_actions == 10


@pytest.mark.parametrize(
    ("replace", "message"),
    [
        (("    #S.E#\n", "    #S.E##\n"), "grid.map: 맵의 모든 줄 길이가 같아야 한다"),
        (("    #S.E#\n", "    #SSE#\n"), "시작 위치(S)는 정확히 1개여야 한다(현재 2개)"),
        (("    #S.E#\n", "    #S?E#\n"), "맵에 쓸 수 없는 글자가 있다: '?'"),
        (("  dir: E", "  dir: X"), "grid.dir: 허용되지 않는 값"),
        (("  max_actions: 10", "  max_actions: 501"), "grid.max_actions: 값이 너무 크다"),
        (("    goal: reach_exit", "    goal: collect_all"), "collect_all 목표에는 맵에 동전(C)"),
        (
            ("    goal: reach_exit", "    goal: reach_exit\n    bonus: true"),
            "보너스가 아닌 game Check",
        ),
        (("type: grid", "type: quiz"), "quiz 유형에는 grid 필드를 쓰지 않는다"),
    ],
)
def test_grid_스키마_오류(tmp_path, replace, message):  # M3 AC-06
    messages = _grid_errors(tmp_path, GRID_STAGE.replace(*replace))
    assert any(message in m for m in messages), messages


def test_quiz에_game_Check는_안_된다(tmp_path):
    text = GOOD_STAGE.replace("hints:", "  - id: g\n    kind: game\n    goal: reach_exit\nhints:")
    messages = _grid_errors(tmp_path, text)
    assert any("game Check는 grid 유형에서만 쓴다" in m for m in messages), messages
