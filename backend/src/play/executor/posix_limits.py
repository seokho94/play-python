"""Linux·macOS 하위 프로세스 제한. Windows에서는 쓰지 않는다(M6 컨테이너 작업 때 시험)."""


def make_preexec(memory_limit_bytes: int):
    def preexec() -> None:
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (memory_limit_bytes, memory_limit_bytes))
        # 이 사용자의 프로세스 수 상한을 0으로 두어 새 프로세스 생성을 막는다
        resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))

    return preexec
