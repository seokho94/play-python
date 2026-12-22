"""값 비교 규칙(M1 기능 정의서 4.4절)."""

import pytest

from play.judge.values import values_equal
from play.sandbox.jsonvalue import Unrepresentable, to_json_value


@pytest.mark.parametrize(
    ("expected", "actual", "equal"),
    [
        (True, True, True),
        (True, 1, False),
        (1, True, False),
        (3, 3, True),
        (3, 3.0, False),
        (0.3, 0.1 + 0.2, True),
        (3.0, 3, True),
        (0.5, 0.6, False),
        (False, 0, False),
        (None, None, True),
        (None, 0, False),
        ("a", "a", True),
        ("1", 1, False),
        ([1, 2], [1, 2], True),
        ([1, 2], [1, 2, 3], False),
        ([True], [1], False),
        ({"a": 1}, {"a": 1}, True),
        ({"a": 1}, {"a": 1, "b": 2}, False),
        ({"a": [1.0]}, {"a": [1.0000000001]}, True),
    ],
)
def test_비교_규칙(expected, actual, equal):  # AC-12
    assert values_equal(expected, actual) is equal


def test_abs_tol():
    assert values_equal(1.0, 1.05, abs_tol=0.1)
    assert not values_equal(1.0, 1.05)


def test_튜플은_리스트로():
    assert to_json_value((1, (2, 3))) == [1, [2, 3]]


@pytest.mark.parametrize(
    "value", [{1, 2}, float("nan"), float("inf"), {1: "a"}, object(), b"bytes"]
)
def test_표현할_수_없는_값(value):
    with pytest.raises(Unrepresentable):
        to_json_value(value)


def test_깊이_상한():
    value: list = []
    for _ in range(30):
        value = [value]
    with pytest.raises(Unrepresentable):
        to_json_value(value)
