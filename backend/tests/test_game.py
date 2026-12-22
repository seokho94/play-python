"""게임 규칙과 서버 재적용(M3 AC-01, AC-02)."""

import pytest

from play.sandbox.game import Stop, World, replay

MAP = """\
#######
#S..C.#
#.###.#
#...M.E
#######
"""


def world(map_text: str = MAP, direction: str = "E", max_actions: int = 50) -> World:
    return World({"map": map_text, "dir": direction, "max_actions": max_actions})


def test_맵_읽기():
    w = world()
    assert (w.width, w.height) == (7, 5)
    assert w.pos == (1, 1) and w.dir == "E"
    assert w.coins == {(4, 1)} and w.monsters == {(4, 3)} and w.exits == {(6, 3)}


def test_이동과_이벤트():
    w = world()
    w.act("move")
    assert w.pos == (2, 1)
    assert w.events == [{"action": "move", "pos": [2, 1], "dir": "E", "actions": 1}]


@pytest.mark.parametrize(
    ("action", "expected"),
    [("turn_left", ["N", "W", "S", "E"]), ("turn_right", ["S", "W", "N", "E"])],
)
def test_회전(action, expected):
    w = world()
    dirs = []
    for _ in range(4):
        w.act(action)
        dirs.append(w.dir)
    assert dirs == expected
    assert w.pos == (1, 1)


def test_벽에_부딪히면_멈춘다():
    w = world(direction="N")
    with pytest.raises(Stop) as info:
        w.act("move")
    assert info.value.reason == "bump"
    assert w.pos == (1, 1)
    assert w.events[-1] == {"action": "move", "pos": [1, 1], "dir": "N", "actions": 1, "bump": True}


def test_맵_밖으로_나가면_부딪힘():
    w = world("S.E\n", "W", 10)
    with pytest.raises(Stop):
        w.act("move")
    assert w.stop_reason == "bump"


def test_몬스터_칸으로_이동하면_부딪힘():
    w = world("SM.E\n....\n", "E", 10)
    with pytest.raises(Stop):
        w.act("move")


def test_줍기와_헛손질():
    w = world()
    w.act("pick")
    assert w.events[-1]["miss"] is True
    for _ in range(3):
        w.act("move")
    w.act("pick")
    assert w.coins == set()
    assert w.events[-1]["tile"] == {"at": [4, 1], "to": "."}


def test_처치와_헛손질():
    w = world("SM.E\n....\n", "E", 10)
    w.act("attack")
    assert w.monsters == set()
    assert w.events[-1]["tile"] == {"at": [1, 0], "to": "."}
    w.act("attack")
    assert w.events[-1]["miss"] is True
    w.act("move")
    assert w.pos == (1, 0)


def test_조회는_행동_수를_쓰지_않는다():
    w = world()
    assert w.front_is_clear() is True
    assert w.front_is_monster() is False
    assert w.on_coin() is False
    assert w.at_exit() is False
    assert w.count == 0 and w.events == []


def test_조회_결과():
    w = world("SM.E\n....\n", "E", 10)
    assert w.front_is_monster() is True
    assert w.front_is_clear() is False
    w2 = world("SE\n..\n", "E", 10)
    w2.act("move")
    assert w2.at_exit() is True


def test_행동_수_상한():
    w = world(max_actions=2)
    w.act("turn_left")
    w.act("turn_right")
    with pytest.raises(Stop) as info:
        w.act("turn_left")
    assert info.value.reason == "max_actions"
    assert w.count == 2
    assert w.attempted == ["turn_left", "turn_right", "turn_left"]


def test_멈춘_뒤에는_행동과_조회가_모두_멈춘다():
    w = world(direction="N")
    with pytest.raises(Stop):
        w.act("move")
    with pytest.raises(Stop):
        w.act("turn_left")
    with pytest.raises(Stop):
        w.front_is_clear()
    assert w.dir == "N" and len(w.events) == 1


def test_api_함수는_인자를_받지_않는다():
    functions = world().api()
    assert sorted(functions) == sorted(
        [
            "move",
            "turn_left",
            "turn_right",
            "attack",
            "pick",
            "front_is_clear",
            "front_is_monster",
            "on_coin",
            "at_exit",
        ]
    )
    with pytest.raises(TypeError, match=r"move\(\) takes 0 positional arguments"):
        functions["move"](3)


SOLUTION_ACTIONS = ["move", "move", "move", "pick", "move", "turn_right", "move", "move"]


def test_재적용은_실행기_안_상태와_같다():  # AC-02
    inside = world()
    for name in SOLUTION_ACTIONS:
        inside.act(name)
    again = replay({"map": MAP, "dir": "E", "max_actions": 50}, inside.attempted)
    assert again.events == inside.events
    assert again.summary() == inside.summary()


def test_재적용_목록_자르기():
    grid = {"map": MAP, "dir": "E", "max_actions": 3}
    w = replay(grid, ["turn_left"] * 1000)
    assert w.count == 3 and w.stop_reason == "max_actions"


def test_재적용_알_수_없는_행동():
    w = replay({"map": MAP, "dir": "E", "max_actions": 50}, ["move", "teleport", "move"])
    assert w.stop_reason == "invalid"
    assert w.pos == (2, 1)


def test_재적용은_벽_통과를_허용하지_않는다():
    w = replay({"map": MAP, "dir": "N", "max_actions": 50}, ["move", "move", "move"])
    assert w.stop_reason == "bump" and w.pos == (1, 1)


def test_요약():
    w = replay({"map": MAP, "dir": "E", "max_actions": 50}, ["move", "move", "move", "pick"])
    assert w.summary() == {
        "pos": [4, 1],
        "dir": "E",
        "actions": 4,
        "max_actions": 50,
        "stop_reason": None,
        "coins": [1, 1],
        "monsters": [0, 1],
    }
