"""API(AC-06~15)."""

import json
import logging
import time

from sqlalchemy import func, select

from play.models import Submission

SOLUTION_A = {"code": "print(1)"}
SOLUTION_B = {
    "code": (
        "def double(n):\n    return n * 2\nsecret = 'SECRET_VALUE_42'\nprint('HIDDEN_OUTPUT_77')\n"
    )
}


def _clear(client, stage_id, body):
    response = client.post(f"/api/stages/{stage_id}/submissions", json=body)
    assert response.status_code == 200, response.text
    assert response.json()["passed"] is True
    return response.json()


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_처음_상태(client):  # AC-06
    data = client.get("/api/chapters").json()
    assert data["user"]["display_name"] == "게스트"
    assert data["continue_stage_id"] == "ch01-s01"
    assert data["continue_stage_title"] == "출력"
    assert [(c["id"], c["locked"]) for c in data["chapters"]] == [("ch01", False), ("ch02", True)]
    assert data["chapters"][0]["max_stars"] == 6


def test_챕터_상세와_잠긴_챕터(client):
    data = client.get("/api/chapters/ch01").json()
    assert [s["state"] for s in data["stages"]] == ["open", "locked"]
    assert data["position"] == 1
    assert client.get("/api/chapters/ch02").status_code == 403
    assert client.get("/api/chapters/nope").status_code == 404


def test_잠긴_스테이지와_없는_스테이지(client):  # AC-07
    assert client.get("/api/stages/ch01-s02").status_code == 403
    assert client.post("/api/stages/ch01-s02/submissions", json=SOLUTION_B).status_code == 403
    assert client.post("/api/stages/ch01-s02/hints/next").status_code == 403
    assert client.put("/api/stages/ch01-s02/draft", json={"code": ""}).status_code == 403
    assert client.get("/api/stages/nope").status_code == 404
    assert client.get("/api/stages/nope").json()["detail"] == "없는 스테이지다"


def test_숨김_필드는_보내지_않는다(client):  # AC-08
    _clear(client, "ch01-s01", SOLUTION_A)
    response = client.get("/api/stages/ch01-s02")
    body = response.text
    for secret in ("31337", "62674", "SECRET_VALUE_42", "HIDDEN_OUTPUT_77", "solution", "힌트 B"):
        assert secret not in body, secret
    data = response.json()
    func_check = next(c for c in data["checks"] if c["kind"] == "function")
    assert func_check["cases"] == [
        {"args": [2], "kwargs": {}, "expected": 4, "args_repr": "2", "expected_repr": "4"}
    ]
    assert func_check["hidden_count"] == 1
    assert data["hints_total"] == 1 and data["hints_opened"] == []


def test_스테이지_상세(client):
    data = client.get("/api/stages/ch01-s01").json()
    assert data["draft_code"] is None
    assert data["starter_code"] == ""
    assert data["next_stage_id"] == "ch01-s02"
    assert (data["chapter_position"], data["stage_position"]) == (1, 1)
    assert data["checks"] == [{"id": "out", "kind": "output", "bonus": False, "expected": "1"}]


def test_모범_답안_제출(client, db_session):  # AC-09
    data = _clear(client, "ch01-s01", SOLUTION_A)
    assert data["stars"] == 3
    assert data["progress"] == {"cleared": True, "best_stars": 3}
    assert data["next_stage_id"] == "ch01-s02"
    assert data["submission_id"] > 0
    assert client.get("/api/stages/ch01-s02").status_code == 200
    count = db_session.scalar(select(func.count()).select_from(Submission))
    assert count == 1


def test_챕터를_모두_완료하면_다음_챕터가_열린다(client):
    _clear(client, "ch01-s01", SOLUTION_A)
    _clear(client, "ch01-s02", SOLUTION_B)
    data = client.get("/api/chapters").json()
    assert [c["locked"] for c in data["chapters"]] == [False, False]
    assert data["continue_stage_id"] == "ch02-s01"
    assert data["total_stars"] == 6


def test_다음_스테이지가_다른_챕터인지_알린다(client):  # M18 AC-08
    assert client.get("/api/stages/ch01-s01").json()["next_new_chapter"] is False
    first = _clear(client, "ch01-s01", SOLUTION_A)
    assert first["next_new_chapter"] is False
    assert client.get("/api/stages/ch01-s02").json()["next_new_chapter"] is True
    last = _clear(client, "ch01-s02", SOLUTION_B)
    assert (last["next_stage_id"], last["next_new_chapter"]) == ("ch02-s01", True)


def test_힌트를_열면_별이_1개_줄고_최고_별점은_유지(client):  # AC-10, M9 별점 규칙
    _clear(client, "ch01-s01", SOLUTION_A)
    hint = client.post("/api/stages/ch01-s01/hints/next").json()
    assert hint == {"hints_opened": ["첫 힌트"], "hints_total": 2}
    data = _clear(client, "ch01-s01", SOLUTION_A)
    # 보너스 조건이 없는 스테이지: 통과 + 보너스(없음) = 2개
    assert data["stars"] == 2
    assert data["hints_opened"] == 1
    assert data["progress"]["best_stars"] == 3


def test_힌트는_전체_수를_넘지_않는다(client):
    for _ in range(4):
        data = client.post("/api/stages/ch01-s01/hints/next").json()
    assert data["hints_opened"] == ["첫 힌트", "둘째 힌트"]
    assert client.get("/api/stages/ch01-s01").json()["progress"]["hints_opened"] == 2


def test_에러_해설(client):  # AC-11
    def guide(code):
        body = client.post("/api/stages/ch01-s01/submissions", json={"code": code}).json()
        return body["error_guide"]["key"] if body["error_guide"] else None

    assert guide("print(hp)") == "NameError"
    assert guide("while True:\n    pass") == "Timeout"
    assert guide("x = bytearray(500 * 1024 * 1024)") == "MemoryLimit"
    assert guide("print(") == "SyntaxError"
    assert guide("print(2)") is None


def test_코드_크기_413(client):  # AC-12
    big = {"code": "x" * 10_241}
    assert client.put("/api/stages/ch01-s01/draft", json=big).status_code == 413
    assert client.post("/api/stages/ch01-s01/submissions", json=big).status_code == 413
    ok = {"code": "x" * 10_240}
    assert client.put("/api/stages/ch01-s01/draft", json=ok).status_code == 200


def test_요청_형식_오류_422(client):
    assert client.post("/api/stages/ch01-s01/submissions", json={}).status_code == 422


def test_작성_중_코드(client):  # AC-13
    client.put("/api/stages/ch01-s01/draft", json={"code": "print('작성 중')"})
    assert client.get("/api/stages/ch01-s01").json()["draft_code"] == "print('작성 중')"
    client.post("/api/stages/ch01-s01/submissions", json={"code": "print(5)"})
    assert client.get("/api/stages/ch01-s01").json()["draft_code"] == "print(5)"


def test_제출_로그(client, caplog):  # AC-14
    with caplog.at_level(logging.INFO, logger="play.submissions"):
        _clear(client, "ch01-s01", SOLUTION_A)
    line = next(r.getMessage() for r in caplog.records if r.name == "play.submissions")
    assert line.startswith("submission user=1 stage=ch01-s01 status=ok passed=true stars=3 ms=")


def test_응답_시간(client):  # AC-15
    started = time.perf_counter()
    _clear(client, "ch01-s01", SOLUTION_A)
    assert time.perf_counter() - started < 1.0


def test_제출_기록에_스테이지_버전(client, db_session):
    _clear(client, "ch01-s01", SOLUTION_A)
    row = db_session.scalars(select(Submission)).one()
    assert len(row.stage_version) == 16
    assert row.result["passed"] is True


def test_캐릭터_조작형_상세와_제출(client):  # M3 AC-08
    _clear(client, "ch01-s01", SOLUTION_A)
    _clear(client, "ch01-s02", SOLUTION_B)
    _clear(client, "ch02-s01", SOLUTION_A)
    detail = client.get("/api/stages/ch02-s02").json()
    assert detail["type"] == "grid"
    assert detail["grid"] == {"map": "#####\n#S.E#\n#####\n", "dir": "E", "max_actions": 10}
    assert detail["checks"] == [
        {"id": "exit", "kind": "game", "bonus": False, "goal": "reach_exit"}
    ]

    data = _clear(client, "ch02-s02", {"code": "move()\nmove()\n"})
    assert [e["pos"] for e in data["events"]] == [[2, 1], [3, 1]]
    assert data["game"]["pos"] == [3, 1] and data["game"]["stop_reason"] is None

    failed = client.post(
        "/api/stages/ch02-s02/submissions", json={"code": "turn_left()\nmove()"}
    ).json()
    assert failed["passed"] is False
    assert failed["game"]["stop_reason"] == "bump"
    assert failed["error_guide"] is None


def test_문제_풀이형_제출에는_게임_결과가_없다(client):
    data = _clear(client, "ch01-s01", SOLUTION_A)
    assert data["events"] is None and data["game"] is None
    assert client.get("/api/stages/ch01-s01").json()["grid"] is None


# ---- M8: 실행(판정 없음) ----


def test_실행은_출력만_돌려주고_기록하지_않는다(client, db_session):  # M8 AC-01
    response = client.post("/api/stages/ch01-s01/runs", json={"code": "print(1)\nprint('둘')"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["stdout"] == "1\n둘\n"
    for key in ("checks", "passed", "stars", "progress", "submission_id"):
        assert key not in data
    assert db_session.scalar(select(func.count()).select_from(Submission)) == 0
    detail = client.get("/api/stages/ch01-s01").json()
    assert detail["progress"] == {"cleared": False, "best_stars": 0, "hints_opened": 0}
    assert detail["draft_code"] == "print(1)\nprint('둘')"
    # 정답을 실행해도 다음 스테이지는 열리지 않는다
    client.post("/api/stages/ch01-s01/runs", json=SOLUTION_A)
    assert client.get("/api/stages/ch01-s02").status_code == 403


def test_실행은_함수_테스트_입력을_쓰지_않는다(client):  # M8 AC-04
    _clear(client, "ch01-s01", SOLUTION_A)
    code = "def double(n):\n    print('호출', n)\n    return n * 2\n"
    data = client.post("/api/stages/ch01-s02/runs", json={"code": code}).json()
    assert data["stdout"] == ""
    code_with_call = code + "print(double(3))\n"
    data = client.post("/api/stages/ch01-s02/runs", json={"code": code_with_call}).json()
    assert data["stdout"] == "호출 3\n6\n"
    assert "31337" not in json.dumps(data)


def test_실행_에러_해설(client):
    data = client.post("/api/stages/ch01-s01/runs", json={"code": "print(hp)"}).json()
    assert data["status"] == "error"
    assert data["error"]["type"] == "NameError"
    assert data["error_guide"]["key"] == "NameError"
    syntax = client.post("/api/stages/ch01-s01/runs", json={"code": "print("}).json()
    assert syntax["error_guide"]["key"] == "SyntaxError"
    ok = client.post("/api/stages/ch01-s01/runs", json={"code": "print(1)"}).json()
    assert ok["error_guide"] is None


def test_실행_캐릭터_조작형(client):
    _clear(client, "ch01-s01", SOLUTION_A)
    _clear(client, "ch01-s02", SOLUTION_B)
    _clear(client, "ch02-s01", SOLUTION_A)
    data = client.post("/api/stages/ch02-s02/runs", json={"code": "move()\nmove()"}).json()
    assert [e["pos"] for e in data["events"]] == [[2, 1], [3, 1]]
    assert data["game"]["pos"] == [3, 1]
    assert client.get("/api/stages/ch02-s02").json()["progress"]["cleared"] is False


def test_실행_오류_응답(client):
    assert client.post("/api/stages/ch01-s02/runs", json={"code": ""}).status_code == 403
    assert client.post("/api/stages/nope/runs", json={"code": ""}).status_code == 404
    assert client.post("/api/stages/ch01-s01/runs", json={"code": "x" * 10_241}).status_code == 413


def test_실행_로그(client, caplog):
    with caplog.at_level(logging.INFO, logger="play.runs"):
        client.post("/api/stages/ch01-s01/runs", json={"code": "print(1)"})
    line = next(r.getMessage() for r in caplog.records if r.name == "play.runs")
    assert line.startswith("run user=1 stage=ch01-s01 status=ok ms=")
