"""출력 비교(FR-JDG-01)."""


def normalize_output(text: str) -> list[str]:
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def compare_output(expected: str, actual: str) -> tuple[bool, str]:
    exp = normalize_output(expected)
    act = normalize_output(actual)
    if exp == act:
        return True, "출력이 같다"
    for i, (e, a) in enumerate(zip(exp, act, strict=False), start=1):
        if e != a:
            return False, f"{i}번째 줄이 다르다"
    return False, f"출력 줄 수가 다르다(기대 {len(exp)}줄, 실제 {len(act)}줄)"
