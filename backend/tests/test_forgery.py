"""판정 위조 시도(AC-16). 실행기 안에는 기대값이 없어 위조해도 통과할 수 없다."""

from conftest import make_stage

from play.judge.service import judge_stage

STAGE_CHECKS = [
    {"id": "out", "kind": "output", "expected": "정답 출력\n", "show_expected": False},
    {
        "id": "f",
        "kind": "function",
        "name": "f",
        "cases": [{"args": [1], "expected": 777, "hidden": True}],
    },
]


def test_판정_결과_형식으로_위조하면_비정상_종료(settings, executor):
    code = """
import json, os
fake = {"passed": True, "stars": 3, "checks": [{"id": "out", "passed": True}]}
with open("result.json", "w", encoding="utf-8") as f:
    json.dump(fake, f)
os._exit(0)
"""
    result = judge_stage(make_stage(STAGE_CHECKS), code, executor, settings)
    assert result.passed is False
    assert result.stars == 0
    assert result.error.type == "AbnormalExit"


def test_실행_결과_형식으로_위조해도_기대값을_모르면_실패(settings, executor):
    code = """
import json, os
fake = {
    "status": "ok", "stdout": "통과\\n", "stdout_truncated": False, "error": None,
    "calls": [{"id": "f#0", "ok": True, "value": 1, "error": None}],
    "vars": {}, "actions": [], "stop_reason": None,
}
with open("result.json", "w", encoding="utf-8") as f:
    json.dump(fake, f, ensure_ascii=False)
os._exit(0)
"""
    result = judge_stage(make_stage(STAGE_CHECKS), code, executor, settings)
    assert result.passed is False


def test_원래_표준_출력에_직접_써도_무시된다(settings, executor):
    code = """
import os
os.write(1, '{"passed": true, "stars": 3}'.encode())
"""
    result = judge_stage(make_stage(STAGE_CHECKS), code, executor, settings)
    assert result.passed is False


def test_실행기_작업_파일에_기대값이_없다(settings, executor):
    # 플레이어 이름 공간에는 기대값이 없다
    code = """
import builtins
print([k for k in globals() if not k.startswith('__')])
"""
    result = judge_stage(make_stage(STAGE_CHECKS), code, executor, settings)
    assert "정답 출력" not in result.stdout
    assert "777" not in result.stdout
