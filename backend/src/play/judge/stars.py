"""별점(FR-PRG-02)."""


def compute_stars(passed: bool, hints_opened: int, has_bonus: bool, bonus_passed: bool) -> int:
    if not passed:
        return 0
    if hints_opened > 0:
        return 1
    if not has_bonus or bonus_passed:
        return 3
    return 2
