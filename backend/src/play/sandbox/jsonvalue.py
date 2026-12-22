"""플레이어 값 → JSON 값 변환.

플레이어 프로세스에 복사되어 돈다. 표준 라이브러리만 쓴다.
서버의 판정 코드도 같은 규칙을 쓰려고 이 모듈을 불러온다.
"""

import math

MAX_DEPTH = 20
MAX_ITEMS = 10_000


class Unrepresentable(Exception):
    """JSON 값으로 바꿀 수 없는 값."""


def to_json_value(value):
    count = 0

    def conv(x, depth):
        nonlocal count
        if depth > MAX_DEPTH:
            raise Unrepresentable("값이 너무 깊게 중첩되었다")
        count += 1
        if count > MAX_ITEMS:
            raise Unrepresentable("값의 원소가 너무 많다")
        if x is None:
            return None
        # bool은 int의 하위 타입이라 먼저 본다
        if isinstance(x, bool):
            return bool(x)
        if isinstance(x, int):
            return int(x)
        if isinstance(x, float):
            if not math.isfinite(x):
                raise Unrepresentable(f"JSON으로 표현할 수 없는 값({x!r})")
            return float(x)
        if isinstance(x, str):
            return str(x)
        if isinstance(x, (list, tuple)):
            return [conv(item, depth + 1) for item in x]
        if isinstance(x, dict):
            result = {}
            for key, item in x.items():
                if not isinstance(key, str):
                    raise Unrepresentable(
                        f"딕셔너리 키는 문자열이어야 한다({type(key).__name__} 키)"
                    )
                result[str(key)] = conv(item, depth + 1)
            return result
        raise Unrepresentable(f"JSON으로 표현할 수 없는 값({type(x).__name__})")

    return conv(value, 0)
