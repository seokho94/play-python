"""로컬 프로세스 실행기(개발용). 격리가 아니므로 외부 공개 서버에서 쓰지 않는다."""

import json
import logging
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

from pydantic import ValidationError

from play.config import Settings
from play.executor.base import ExecError, ExecJob, ExecResult, RunnerOutput

log = logging.getLogger(__name__)

SANDBOX_DIR = Path(__file__).resolve().parent.parent / "sandbox"
SANDBOX_FILES = ("runner.py", "jsonvalue.py", "game.py")
IS_WINDOWS = sys.platform == "win32"
CREATE_NO_WINDOW = 0x08000000
# 가상환경의 python.exe는 기본 인터프리터를 하위 프로세스로 다시 띄운다.
# Job Object가 프로세스를 1개로 제한하므로 기본 인터프리터를 직접 실행한다.
# runner는 표준 라이브러리만 쓰고 -I 모드라 가상환경의 패키지가 필요 없다.
PLAYER_PYTHON = getattr(sys, "_base_executable", None) or sys.executable


class _CappedReader(threading.Thread):
    """파이프를 끝까지 비우되 상한까지만 모은다."""

    def __init__(self, stream, limit: int):
        super().__init__(daemon=True)
        self._stream = stream
        self._limit = limit
        self.data = bytearray()
        self.truncated = False

    def run(self) -> None:
        try:
            while chunk := self._stream.read(8192):
                room = self._limit - len(self.data)
                if room > 0:
                    self.data += chunk[:room]
                if len(chunk) > room:
                    self.truncated = True
        except OSError, ValueError:
            pass

    def text(self) -> str:
        return bytes(self.data).decode("utf-8", "replace")


class LocalProcessExecutor:
    def __init__(self, settings: Settings):
        self._settings = settings
        self._semaphore = threading.BoundedSemaphore(settings.max_concurrency)
        self._lock = threading.Lock()
        self._active = 0
        self.peak_active = 0  # 시험용: 동시에 돈 하위 프로세스 최대 수

    def run(self, job: ExecJob) -> ExecResult:
        with self._semaphore:
            with self._lock:
                self._active += 1
                self.peak_active = max(self.peak_active, self._active)
            try:
                return self._run(job)
            finally:
                with self._lock:
                    self._active -= 1

    def _run(self, job: ExecJob) -> ExecResult:
        started = time.perf_counter()
        run_dir = self._settings.runs_dir / uuid.uuid4().hex
        try:
            run_dir.mkdir(parents=True)
            for name in SANDBOX_FILES:
                shutil.copyfile(SANDBOX_DIR / name, run_dir / name)
            (run_dir / "job.json").write_text(job.model_dump_json(), encoding="utf-8")
            result = self._spawn(job, run_dir)
        except OSError as exc:
            log.exception("실행기 내부 오류")
            result = ExecResult(
                status="internal",
                error=ExecError(type="ExecutorError", message=str(exc)),
            )
        finally:
            shutil.rmtree(run_dir, ignore_errors=True)
            if run_dir.exists():
                log.warning("실행 임시 폴더를 지우지 못했다: %s", run_dir)
        result.duration_ms = int((time.perf_counter() - started) * 1000)
        return result

    def _spawn(self, job: ExecJob, run_dir: Path) -> ExecResult:
        limits = job.limits
        memory_bytes = limits.memory_mb * 1024 * 1024
        env = {"PYTHONIOENCODING": "utf-8"}
        popen_kwargs: dict = {}
        job_object = None
        if IS_WINDOWS:
            env["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", r"C:\Windows")
            popen_kwargs["creationflags"] = CREATE_NO_WINDOW
        else:
            from play.executor.posix_limits import make_preexec

            env["PATH"] = os.environ.get("PATH", "/usr/bin:/bin")
            env["LANG"] = "C.UTF-8"
            popen_kwargs["preexec_fn"] = make_preexec(memory_bytes)
            popen_kwargs["start_new_session"] = True

        proc = subprocess.Popen(
            [PLAYER_PYTHON, "-I", "runner.py"],
            cwd=run_dir,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            **popen_kwargs,
        )
        try:
            if IS_WINDOWS:
                from play.executor.winjob import JobObject

                # 프로세스 시작과 할당 사이에 짧은 틈이 있다(개발용으로 받아들인다)
                job_object = JobObject(memory_bytes)
                job_object.assign(proc.pid)

            out_reader = _CappedReader(proc.stdout, limits.stdout_bytes)
            err_reader = _CappedReader(proc.stderr, limits.stderr_bytes)
            out_reader.start()
            err_reader.start()

            timed_out = False
            try:
                proc.wait(timeout=limits.time_sec)
            except subprocess.TimeoutExpired:
                timed_out = True
                self._kill(proc, job_object)
                proc.wait()
            out_reader.join(timeout=1)
            err_reader.join(timeout=1)
        finally:
            if proc.poll() is None:
                self._kill(proc, job_object)
                proc.wait()
            if job_object is not None:
                job_object.close()

        stderr = err_reader.text()
        if timed_out:
            return ExecResult(
                status="timeout",
                stdout=out_reader.text(),
                stdout_truncated=out_reader.truncated,
                stderr=stderr,
            )

        runner_output = self._read_result(run_dir / "result.json")
        if runner_output is not None:
            return ExecResult(**runner_output.model_dump(), stderr=stderr)

        last_line = stderr.strip().splitlines()[-1] if stderr.strip() else ""
        if last_line.startswith("MemoryError"):
            return ExecResult(status="memory", stdout=out_reader.text(), stderr=stderr)
        return ExecResult(
            status="error",
            stdout=out_reader.text(),
            stdout_truncated=out_reader.truncated,
            stderr=stderr,
            error=ExecError(
                type="AbnormalExit",
                message=f"프로그램이 결과를 남기지 않고 끝났다(종료 코드 {proc.returncode})",
            ),
        )

    @staticmethod
    def _read_result(path: Path) -> RunnerOutput | None:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return RunnerOutput.model_validate(data)
        except OSError, ValueError, ValidationError:
            return None

    @staticmethod
    def _kill(proc: subprocess.Popen, job_object) -> None:
        if job_object is not None:
            job_object.terminate()
            return
        if IS_WINDOWS:
            proc.kill()
            return
        import signal

        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
