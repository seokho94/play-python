"""별점(FR-PRG-02, M9 변경): 만족한 조건 수. 통과하지 못하면 0개."""


def compute_stars(passed: bool, hints_opened: int, has_bonus: bool, bonus_passed: bool) -> int:
    if not passed:
        return 0
    no_hints = hints_opened == 0
    # 보너스 조건이 없는 스테이지는 보너스를 만족한 것으로 본다
    bonus_ok = not has_bonus or bonus_passed
    return 1 + int(no_hints) + int(bonus_ok)
