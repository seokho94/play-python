"""시작 코드와 비교하는 판정(M20): 빈칸(`blank`), 고치기(`change`). 실행 없이 글자로만 본다."""

import difflib
import re

from play.content.schema import BLANK, ChangeCheck

UNFILLED = f"채우지 않은 빈칸({BLANK})이 있다"
CHANGED_OUTSIDE = f"빈칸({BLANK}) 밖의 코드를 바꿨다. 처음 코드로 돌아가 빈칸만 채운다"
FILLED = "빈칸만 채웠다"


def _lines(code: str) -> list[str]:
    """줄 끝 공백과 끝 빈 줄을 지운 줄 목록. 편집기가 남기는 공백 차이로 실패하지 않게 한다."""
    lines = [line.rstrip() for line in code.replace("\r\n", "\n").split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def evaluate_blank(starter: str, code: str) -> tuple[bool, str]:
    """고정 조각이 순서대로 그대로 있고, 빈칸 자리마다 줄바꿈 없는 1글자 이상이 왔는가."""
    template = "\n".join(_lines(starter))
    player = "\n".join(_lines(code))
    pattern = "([^\n]+?)".join(re.escape(part) for part in template.split(BLANK))
    match = re.fullmatch(pattern, player)
    if match is None:
        return False, CHANGED_OUTSIDE
    if any(BLANK in filled for filled in match.groups()):
        return False, UNFILLED
    return True, FILLED


def changed_lines(starter: str, code: str) -> int:
    """바꾼 줄 수: 고친 구간마다 max(지운 줄, 더한 줄)의 합."""
    matcher = difflib.SequenceMatcher(a=_lines(starter), b=_lines(code), autojunk=False)
    total = 0
    for tag, a1, a2, b1, b2 in matcher.get_opcodes():
        if tag != "equal":
            total += max(a2 - a1, b2 - b1)
    return total


def evaluate_change(check: ChangeCheck, starter: str, code: str) -> tuple[bool, str]:
    count = changed_lines(starter, code)
    if count > check.max_lines:
        return False, f"{count}줄 바꿨다. {check.max_lines}줄까지만 바꾼다"
    return True, f"{count}줄 바꿨다(최대 {check.max_lines}줄)"
