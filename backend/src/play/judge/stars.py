"""별점(FR-PRG-02, M9 변경): 만족한 조건 수. 통과하지 못하면 0개."""

# 통과, 힌트 없이, 보너스. 화면은 frontend/src/lib/stars.ts에 같은 값을 둔다
MAX_STARS = 3


def compute_stars(passed: bool, hints_opened: int, has_bonus: bool, bonus_passed: bool) -> int:
    if not passed:
        return 0
    no_hints = hints_opened == 0
    # 보너스 조건이 없는 스테이지는 보너스를 만족한 것으로 본다
    bonus_ok = not has_bonus or bonus_passed
    return 1 + int(no_hints) + int(bonus_ok)


def compute_predict_stars(correct: bool, hints_opened: int, first_try: bool) -> int:
    """예측 스테이지(M20, L4): 맞힘 + 힌트 없이 + 첫 답에 맞힘. 찍어서 맞히면 별이 줄어든다."""
    if not correct:
        return 0
    return 1 + int(hints_opened == 0) + int(first_try)
