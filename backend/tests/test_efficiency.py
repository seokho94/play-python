"""M17 효율 문제: 생성기 케이스, 스테이지 시간 제한, 느린 풀이 검사, 던전 규칙, 상세 응답."""

import pytest
from conftest import make_stage
from pydantic import ValidationError

from play.content.check import check_stage
from play.content.loader import ContentError, LoadedStage, load_content
from play.judge.service import build_job, judge_stage

GEN = "def make(rng):\n    return [[rng.randint(1, 9) for _ in range(5)]]\n"


def func_check(cases):
    return {"id": "f", "kind": "function", "name": "total", "cases": cases}


def efficiency_stage(cases, **fields):
    return make_stage([func_check(cases)], **fields)


BASE = [{"args": [[1, 2]], "expected": 3}]


# ---- 스키마 ----


@pytest.mark.parametrize(
    ("case", "message"),
    [
        (
            {"generate": GEN, "args": [1], "expected": 0, "hidden": True},
            "args·kwargs를 쓰지 않는다",
        ),
        ({"generate": GEN, "expected": 0}, "hidden: true여야 한다"),
        ({"generate": "x = 1", "expected": 0, "hidden": True}, "make(rng) 함수가 있어야 한다"),
    ],
    ids=["args", "공개", "make 없음"],
)
def test_생성기_케이스_규칙(case, message):  # AC-01
    with pytest.raises(ValidationError) as info:
        efficiency_stage([*BASE, case])
    assert message in str(info.value)


@pytest.mark.parametrize("limit", [0, 5.5])
def test_시간_제한은_0_초과_5_이하(limit):  # AC-01
    with pytest.raises(ValidationError):
        efficiency_stage(BASE, time_limit_sec=limit)


# ---- 실행·판정 ----


def test_러너가_생성기로_인자를_만든다(settings, executor):  # AC-03
    # 시드 7로 만든 목록의 합: 기대값은 작업 밖에서만 쓴다
    import random

    ns: dict = {}
    exec(GEN, ns)
    expected = sum(ns["make"](random.Random(7))[0])
    stage = efficiency_stage(
        [*BASE, {"generate": GEN, "seed": 7, "expected": expected, "hidden": True}]
    )
    job = build_job(stage, "def total(xs):\n    return sum(xs)\n", settings)
    assert job.calls[1].generate == GEN and job.calls[1].gen_seed == 7
    assert job.calls[1].args == []
    assert str(expected) not in job.model_dump_json().replace(GEN, "")
    result = judge_stage(stage, "def total(xs):\n    return sum(xs)\n", executor, settings)
    assert result.passed is True


def test_생성기_오류는_GeneratorError(settings, executor):  # AC-03
    broken = "def make(rng):\n    raise RuntimeError('작성자 실수')\n"
    stage = efficiency_stage([*BASE, {"generate": broken, "expected": 0, "hidden": True}])
    result = judge_stage(stage, "def total(xs):\n    return sum(xs)\n", executor, settings)
    assert result.passed is False
    assert "숨은 테스트 1개 실패" in result.checks[0].message


def test_생성기_오류_메시지는_결과에_남는다(settings, executor):  # AC-03
    broken = "def make(rng):\n    raise RuntimeError('작성자 실수')\n"
    stage = efficiency_stage([{"generate": broken, "expected": 0, "hidden": True}, *BASE])
    job = build_job(stage, "def total(xs):\n    return sum(xs)\n", settings)
    result = executor.run(job)
    call = next(c for c in result.calls if c.id == "f#0")
    assert call.ok is False and call.error.type == "GeneratorError"


def test_스테이지_시간_제한이_작업_제한이_된다(settings, executor):  # AC-04
    stage = efficiency_stage(BASE, time_limit_sec=0.5)
    assert build_job(stage, "pass", settings).limits.time_sec == 0.5
    assert build_job(efficiency_stage(BASE), "pass", settings).limits.time_sec == (
        settings.time_limit_sec
    )
    slow = "import time\ntime.sleep(0.8)\ndef total(xs):\n    return sum(xs)\n"
    assert judge_stage(stage, slow, executor, settings).status == "timeout"


# ---- 콘텐츠 검사 ----


def loaded(stage):
    from pathlib import Path

    return LoadedStage(id="x", path=Path("x.yaml"), stage=stage)


GOOD = "def total(xs):\n    return sum(xs)\n"


def test_느린_풀이가_통과하면_문제다(settings, executor):  # AC-05
    stage = efficiency_stage(BASE, solution=GOOD, slow_solution=GOOD)
    report = check_stage(loaded(stage), executor, settings)
    assert any("slow_solution이 판정을 통과한다" in p for p in report.problems)


def test_느린_풀이가_시간_초과면_문제없다(settings, executor):
    slow = "import time\ntime.sleep(1)\n" + GOOD
    stage = efficiency_stage(BASE, solution=GOOD, slow_solution=slow, time_limit_sec=0.6)
    report = check_stage(loaded(stage), executor, settings)
    assert report.ok, report.problems


def test_모범_답안이_제한의_절반을_넘으면_문제다(settings, executor):  # AC-05
    sleepy = "import time\ntime.sleep(0.45)\n" + GOOD
    slow = "import time\ntime.sleep(2)\n" + GOOD
    stage = efficiency_stage(BASE, solution=sleepy, slow_solution=slow, time_limit_sec=0.8)
    report = check_stage(loaded(stage), executor, settings)
    assert any("시간 제한의 절반" in p for p in report.problems)


def test_효율_문제에_느린_풀이가_없으면_문제다(settings, executor):
    stage = efficiency_stage(BASE, solution=GOOD, time_limit_sec=1)
    report = check_stage(loaded(stage), executor, settings)
    assert any("slow_solution이 없다" in p for p in report.problems)


# ---- 던전 규칙 ----


def test_던전_효율_방은_느린_풀이가_필요하다(m2_settings):  # AC-02
    folder = m2_settings.content_dir / "dungeon" / "dg01"
    folder.mkdir(parents=True)
    (folder / "floor.yaml").write_text(
        "title: 층\nintro: 소개\nrecommended_chapter: 1\nboss: r01\n", encoding="utf-8"
    )
    cases = "\n".join(
        [
            "      - {args: [[1]], expected: 1}",
            "      - {args: [[2]], expected: 2, hidden: true}",
            "      - {args: [[3]], expected: 3, hidden: true}",
            "      - {args: [[4]], expected: 4, hidden: true}",
        ]
    )
    (folder / "r01.yaml").write_text(
        "type: quiz\ntitle: 방\ngoal: 합\nconcept: 상황\nstarter_code: ''\ntime_limit_sec: 1\n"
        f"checks:\n  - id: f\n    kind: function\n    name: total\n    cases:\n{cases}\n"
        "hints: [힌트]\nsolution: |\n  def total(xs):\n      return sum(xs)\n",
        encoding="utf-8",
    )
    with pytest.raises(ContentError) as info:
        load_content(m2_settings.content_dir)
    assert any("느린 풀이가 있어야 한다" in m for m in info.value.messages)


# ---- 상세 응답 ----


def test_상세_응답은_시간_제한과_큰_입력_수만_보낸다(client, m2_settings):  # AC-05
    from play.content.sync import sync_content
    from play.db import make_engine, make_session_factory

    path = m2_settings.content_dir / "chapters" / "ch01" / "s01.yaml"
    path.write_text(
        path.read_text(encoding="utf-8")
        + "time_limit_sec: 1.5\nslow_solution: SLOW_SECRET_SOLUTION\n",
        encoding="utf-8",
    )
    engine = make_engine(m2_settings.database_url)
    session = make_session_factory(engine)()
    sync_content(session, m2_settings.content_dir)
    session.close()
    engine.dispose()
    response = client.get("/api/stages/ch01-s01")
    data = response.json()
    assert (data["time_limit_sec"], data["large_cases"], data["efficiency"]) == (1.5, 0, True)
    assert "SLOW_SECRET_SOLUTION" not in response.text
