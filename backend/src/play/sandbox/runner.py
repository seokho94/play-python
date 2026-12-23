"""플레이어 프로세스 진입점.

실행기가 임시 폴더에 job.json과 함께 복사해 `python -I runner.py`로 실행한다.
표준 라이브러리만 쓴다. 기대값은 받지 않고 관찰값(출력, 반환값, 변수)만 result.json에 남긴다.
"""

import builtins
import copy
import io
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# -I 모드는 스크립트 폴더를 검색 경로에 넣지 않는다
sys.path.insert(0, HERE)

import game  # noqa: E402
from jsonvalue import Unrepresentable, to_json_value  # noqa: E402

PLAYER_FILE = "<player>"


class CappedWriter(io.TextIOBase):
    """상한까지만 모으는 표준 출력. 시간 초과 때도 출력이 남도록 원래 표준 출력에도 흘려보낸다."""

    def __init__(self, limit_bytes, mirror_fd):
        self._parts = []
        self._size = 0
        self._limit = limit_bytes
        self._mirror_fd = mirror_fd
        self.truncated = False

    @property
    def encoding(self):
        return "utf-8"

    def writable(self):
        return True

    def write(self, s):
        if not isinstance(s, str):
            raise TypeError(f"write() argument must be str, not {type(s).__name__}")
        if self.truncated or not s:
            return len(s)
        data = s.encode("utf-8", "backslashreplace")
        room = self._limit - self._size
        if len(data) > room:
            data = data[:room]
            self.truncated = True
        if data:
            self._parts.append(data)
            self._size += len(data)
            if self._mirror_fd is not None:
                try:
                    os.write(self._mirror_fd, data)
                except OSError:
                    pass
        return len(s)

    def getvalue(self):
        return b"".join(self._parts).decode("utf-8", "ignore")


def describe_error(exc):
    line = None
    tb = exc.__traceback__
    while tb is not None:
        if tb.tb_frame.f_code.co_filename == PLAYER_FILE:
            line = tb.tb_lineno
        tb = tb.tb_next
    if isinstance(exc, SyntaxError) and exc.filename == PLAYER_FILE:
        return {"type": type(exc).__name__, "message": exc.msg, "line": exc.lineno}
    return {"type": type(exc).__name__, "message": str(exc), "line": line}


def run_calls(job, namespace):
    results = []
    for call in job.get("calls", []):
        item = {"id": call["id"], "ok": False, "value": None, "error": None}
        func = namespace.get(call["name"])
        if not callable(func):
            item["error"] = {
                "type": "FunctionNotFound",
                "message": f"함수 {call['name']}를 찾을 수 없다",
                "line": None,
            }
            results.append(item)
            continue
        if call.get("generate"):
            # 큰 입력(M17): 작업 파일을 작게 두려고 여기서 만든다. 생성 시간도 시간 제한에 든다
            try:
                gen_ns = {}
                exec(call["generate"], gen_ns)
                args = list(gen_ns["make"](random.Random(call.get("gen_seed", 0))))
                kwargs = {}
            except MemoryError:
                raise
            except BaseException as exc:
                item["error"] = {"type": "GeneratorError", "message": repr(exc), "line": None}
                results.append(item)
                continue
        else:
            args = copy.deepcopy(call.get("args", []))
            kwargs = copy.deepcopy(call.get("kwargs", {}))
        try:
            value = func(*args, **kwargs)
            item["value"] = to_json_value(value)
            item["ok"] = True
        except Unrepresentable as exc:
            item["error"] = {"type": "Unrepresentable", "message": str(exc), "line": None}
        except MemoryError:
            raise
        except BaseException as exc:  # 플레이어 함수의 SystemExit도 에러로 본다
            item["error"] = describe_error(exc)
        results.append(item)
    return results


def capture_vars(job, namespace):
    result = {}
    for name in job.get("capture_vars", []):
        if name not in namespace:
            result[name] = {"ok": False, "value": None, "reason": f"변수 {name}가 없다"}
            continue
        try:
            result[name] = {"ok": True, "value": to_json_value(namespace[name]), "reason": None}
        except Unrepresentable as exc:
            result[name] = {"ok": False, "value": None, "reason": str(exc)}
    return result


def main():
    job_path = os.path.join(HERE, "job.json")
    with open(job_path, encoding="utf-8") as f:
        job = json.load(f)
    os.remove(job_path)

    out = CappedWriter(job["limits"]["stdout_bytes"], sys.__stdout__.fileno())
    sys.stdout = out
    sys.stdin = io.StringIO(job.get("stdin", ""))
    random.seed(job.get("seed", 0))

    namespace = {"__name__": "__main__", "__builtins__": builtins}
    world = None
    if job.get("grid"):
        world = game.World(job["grid"])
        namespace.update(world.api())
    status = "ok"
    error = None
    calls = []
    variables = {}
    try:
        code = compile(job["code"], PLAYER_FILE, "exec")
        try:
            exec(code, namespace)
        except SystemExit:
            pass  # exit()는 정상 종료로 본다
        except game.Stop:
            pass  # 부딪힘·행동 수 초과는 게임 결과다. 판정은 서버 재적용으로 한다
        # 함수 테스트 중 출력은 버린다. 보여주면 숨은 테스트 입력이 드러난다
        sys.stdout = CappedWriter(0, None)
        calls = run_calls(job, namespace)
        variables = capture_vars(job, namespace)
    except MemoryError:
        status = "memory"
    except BaseException as exc:
        status = "error"
        error = describe_error(exc)

    sys.stdout = sys.__stdout__
    result = {
        "status": status,
        "stdout": out.getvalue(),
        "stdout_truncated": out.truncated,
        "error": error,
        "calls": calls,
        "vars": variables,
        "actions": world.attempted if world else [],
        "stop_reason": world.stop_reason if world else None,
    }
    with open(os.path.join(HERE, "result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
