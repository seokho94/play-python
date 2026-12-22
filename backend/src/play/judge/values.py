"""판정용 값 비교(M1 기능 정의서 4.4절). 타입을 구분한다: 1 == True여도 다르게 본다."""

from typing import Any

DEFAULT_ABS_TOL = 1e-9


def values_equal(expected: Any, actual: Any, abs_tol: float | None = None) -> bool:
    tol = DEFAULT_ABS_TOL if abs_tol is None else abs_tol
    if isinstance(expected, bool):
        return isinstance(actual, bool) and actual == expected
    if isinstance(expected, int):
        return type(actual) is int and actual == expected
    if isinstance(expected, float):
        if isinstance(actual, bool) or not isinstance(actual, (int, float)):
            return False
        return abs(actual - expected) <= tol
    if expected is None:
        return actual is None
    if isinstance(expected, str):
        return isinstance(actual, str) and actual == expected
    if isinstance(expected, (list, tuple)):
        return (
            isinstance(actual, list)
            and len(actual) == len(expected)
            and all(values_equal(e, a, abs_tol) for e, a in zip(expected, actual, strict=True))
        )
    if isinstance(expected, dict):
        return (
            isinstance(actual, dict)
            and actual.keys() == expected.keys()
            and all(values_equal(expected[k], actual[k], abs_tol) for k in expected)
        )
    return False
