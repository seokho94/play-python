"""로컬 프로세스 실행기. 실제 하위 프로세스를 띄운다."""

import json
import time
from concurrent.futures import ThreadPoolExecutor

from conftest import TIME_LIMIT

from play.executor.local import LocalProcessExecutor


def test_정상_실행(executor, make_job):  # AC-02
    result = executor.run(make_job("print('hi')"))
    assert result.status == "ok"
    assert result.stdout == "hi\n"
    assert result.error is None


def test_시간_초과(executor, make_job):  # AC-03
    started = time.perf_counter()
    result = executor.run(make_job("print('start')\nwhile True:\n    pass\n"))
    elapsed = time.perf_counter() - started
    assert result.status == "timeout"
    assert elapsed < TIME_LIMIT + 1
    # 시간 초과 전까지의 출력은 남는다
    assert result.stdout == "start\n"


def test_메모리_초과(executor, make_job):  # AC-04
    result = executor.run(make_job("x = bytearray(500 * 1024 * 1024)"))
    assert result.status == "memory"


def test_하위_프로세스_차단(executor, make_job):  # AC-05
    code = "import subprocess, sys\nsubprocess.run([sys.executable, '-c', 'print(12345)'])\n"
    result = executor.run(make_job(code))
    assert result.status == "error"
    assert "12345" not in result.stdout


def test_출력_상한(executor, make_job, settings):  # AC-06
    result = executor.run(make_job("print('x' * 1024 * 1024)"))
    assert result.status == "ok"
    assert len(result.stdout.encode("utf-8")) <= settings.stdout_limit_bytes
    assert result.stdout_truncated is True


def test_표준_입력(executor, make_job):  # AC-07
    result = executor.run(make_job("print(int(input()) + int(input()))", stdin="3\n4\n"))
    assert result.stdout == "7\n"


def test_입력이_끝나면_EOFError(executor, make_job):
    result = executor.run(make_job("input()"))
    assert result.status == "error"
    assert result.error.type == "EOFError"


def test_예외_줄_번호(executor, make_job):  # AC-08
    result = executor.run(make_job("a = 1\nb = 2\nprint(c)\n"))
    assert result.status == "error"
    assert result.error.type == "NameError"
    assert result.error.line == 3
    assert "runner.py" not in result.model_dump_json()


def test_함수_안_예외는_호출_위치가_아닌_플레이어_줄(executor, make_job):
    code = "def f():\n    return 1 / 0\n\nf()\n"
    result = executor.run(make_job(code))
    assert result.error.type == "ZeroDivisionError"
    assert result.error.line == 2


def test_exit는_정상_종료(executor, make_job):
    code = "print(1)\nexit()\nprint(2)\n"
    result = executor.run(make_job(code, capture_vars=["x"]))
    assert result.status == "ok"
    assert result.stdout == "1\n"


def test_os_exit는_비정상_종료(executor, make_job):
    result = executor.run(make_job("import os\nos._exit(3)"))
    assert result.status == "error"
    assert result.error.type == "AbnormalExit"


def test_함수_호출과_변수(executor, make_job):
    code = "def double(n):\n    return n * 2\nx = {'a': (1, 2)}\ns = {1}\n"
    job = make_job(
        code,
        calls=[{"id": "c0", "name": "double", "args": [3]}, {"id": "c1", "name": "nope"}],
        capture_vars=["x", "y", "s"],
    )
    result = executor.run(job)
    assert result.calls[0].ok and result.calls[0].value == 6
    assert result.calls[1].ok is False
    assert result.calls[1].error.type == "FunctionNotFound"
    assert result.vars["x"].value == {"a": [1, 2]}
    assert result.vars["y"].ok is False
    assert result.vars["s"].ok is False
    assert "set" in result.vars["s"].reason


def test_함수_호출_출력은_버린다(executor, make_job):
    code = "def f(n):\n    print('비밀', n)\n    return n\nprint('본문')\n"
    result = executor.run(make_job(code, calls=[{"id": "c0", "name": "f", "args": [99]}]))
    assert result.stdout == "본문\n"
    assert result.calls[0].value == 99


def test_케이스끼리_인자를_공유하지_않는다(executor, make_job):
    code = "def add(xs):\n    xs.append(1)\n    return len(xs)\n"
    calls = [{"id": "c0", "name": "add", "args": [[]]}, {"id": "c1", "name": "add", "args": [[]]}]
    result = executor.run(make_job(code, calls=calls))
    assert [c.value for c in result.calls] == [1, 1]


def test_시드_고정(executor, make_job):  # AC-18
    code = "import random\nprint(random.randint(1, 100))"
    first = executor.run(make_job(code, seed=7))
    second = executor.run(make_job(code, seed=7))
    assert first.stdout == second.stdout


def test_동시_실행_상한(settings, make_job):  # AC-19
    executor = LocalProcessExecutor(settings)
    job = make_job("import time\ntime.sleep(0.5)")
    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(executor.run, [job] * 8))
    elapsed = time.perf_counter() - started
    assert all(r.status == "ok" for r in results)
    assert settings.max_concurrency == 4
    assert executor.peak_active <= 4
    assert elapsed >= 1.0


def test_임시_폴더_정리(executor, make_job, settings):  # AC-23
    executor.run(make_job("print(1)"))
    executor.run(make_job("while True: pass"))
    assert list(settings.runs_dir.iterdir()) == []


def test_job_json은_실행_중_지워진다(executor, make_job):
    result = executor.run(make_job("import os\nprint(os.path.exists('job.json'))"))
    assert result.stdout == "False\n"


def test_결과는_json으로_직렬화된다(executor, make_job):
    result = executor.run(make_job("print('한글')"))
    assert json.loads(result.model_dump_json())["stdout"] == "한글\n"


GRID = {"map": "#####\n#S.E#\n#####\n", "dir": "E", "max_actions": 10}


def test_grid_작업에_게임_함수가_있다(executor, make_job):
    code = "print(front_is_clear())\nmove()\nmove()\nprint(at_exit())\n"
    result = executor.run(make_job(code, grid=GRID))
    assert result.status == "ok"
    assert result.stdout == "True\nTrue\n"
    assert result.actions == ["move", "move"]
    assert result.stop_reason is None


def test_부딪힘은_정상_종료와_멈춤_이유(executor, make_job):
    result = executor.run(make_job("turn_left()\nmove()\nprint('안 나옴')\n", grid=GRID))
    assert result.status == "ok"
    assert result.stdout == ""
    assert result.stop_reason == "bump"


def test_멈춤을_잡아도_이후_행동은_기록되지_않는다(executor, make_job):  # M3 AC-03
    code = (
        "turn_left()\n"
        "for _ in range(5):\n"
        "    try:\n"
        "        move()\n"
        "    except BaseException:\n"
        "        pass\n"
        "print('계속')\n"
    )
    result = executor.run(make_job(code, grid=GRID))
    assert result.stdout == "계속\n"
    assert result.actions == ["turn_left", "move"]
    assert result.stop_reason == "bump"


def test_except_Exception으로는_멈춤을_잡지_못한다(executor, make_job):
    code = "turn_left()\ntry:\n    move()\nexcept Exception:\n    print('잡힘')\n"
    result = executor.run(make_job(code, grid=GRID))
    assert result.stdout == ""
    assert result.stop_reason == "bump"
