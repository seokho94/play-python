"""진행 규칙(M2 정의서 5.5절)."""

from play.models import Progress
from play.progress import apply_result, compute_open


def test_처음에는_첫_스테이지만_열림():
    assert compute_open(["a", "b", "c"], set()) == {"a": True, "b": False, "c": False}


def test_앞_스테이지를_완료하면_다음이_열림():
    assert compute_open(["a", "b", "c"], {"a"}) == {"a": True, "b": True, "c": False}


def test_완료한_스테이지는_순서가_바뀌어도_열림():
    # 새 스테이지 x가 a 앞에 끼어들어도 이미 완료한 a, b는 열려 있다
    assert compute_open(["x", "a", "b", "c"], {"a", "b"}) == {
        "x": True,
        "a": True,
        "b": True,
        "c": True,
    }


def _progress(**kw) -> Progress:
    return Progress(user_id=1, stage_id="a", cleared=False, best_stars=0, hints_opened=0, **kw)


def test_통과하면_완료와_최고_별점():
    p = _progress()
    apply_result(p, passed=True, stars=2)
    assert p.cleared and p.best_stars == 2 and p.cleared_at is not None


def test_최고_별점은_내려가지_않는다():
    p = _progress()
    apply_result(p, passed=True, stars=3)
    first = p.cleared_at
    apply_result(p, passed=True, stars=1)
    assert p.best_stars == 3
    assert p.cleared_at == first


def test_실패는_진행을_바꾸지_않는다():
    p = _progress()
    apply_result(p, passed=False, stars=0)
    assert not p.cleared and p.best_stars == 0
