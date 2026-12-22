"""격자 맵 게임 규칙(M3 정의서 3절).

플레이어 프로세스에 복사되어 돌고(조회 함수 응답), 서버도 불러온다(행동 재적용).
표준 라이브러리만 쓴다.
"""

DIRS = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
LEFT = {"N": "W", "W": "S", "S": "E", "E": "N"}
RIGHT = {"N": "E", "E": "S", "S": "W", "W": "N"}
ACTIONS = ("move", "turn_left", "turn_right", "attack", "pick")
QUERIES = ("front_is_clear", "front_is_monster", "on_coin", "at_exit")


class Stop(BaseException):
    """게임이 멈췄다. except Exception에 잡히지 않도록 BaseException을 잇는다."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


class World:
    def __init__(self, grid):
        rows = grid["map"].rstrip("\n").split("\n")
        self.width = len(rows[0])
        self.height = len(rows)
        self.walls = set()
        self.exits = set()
        self.coins = set()
        self.monsters = set()
        start = None
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == "#":
                    self.walls.add((x, y))
                elif ch == "S":
                    start = (x, y)
                elif ch == "E":
                    self.exits.add((x, y))
                elif ch == "C":
                    self.coins.add((x, y))
                elif ch == "M":
                    self.monsters.add((x, y))
        if start is None:
            raise ValueError("시작 위치(S)가 없다")
        self.pos = start
        self.dir = grid["dir"]
        self.max_actions = grid["max_actions"]
        self.total_coins = len(self.coins)
        self.total_monsters = len(self.monsters)
        self.count = 0
        self.attempted = []
        self.events = []
        self.stop_reason = None

    # ---- 내부 ----

    def _front(self):
        dx, dy = DIRS[self.dir]
        return (self.pos[0] + dx, self.pos[1] + dy)

    def _inside(self, p):
        return 0 <= p[0] < self.width and 0 <= p[1] < self.height

    def _passable(self, p):
        return self._inside(p) and p not in self.walls and p not in self.monsters

    def _check_stopped(self):
        if self.stop_reason is not None:
            raise Stop(self.stop_reason)

    def _stop(self, reason):
        self.stop_reason = reason
        raise Stop(reason)

    def _event(self, action, **extra):
        event = {
            "action": action,
            "pos": [self.pos[0], self.pos[1]],
            "dir": self.dir,
            "actions": self.count,
        }
        event.update(extra)
        self.events.append(event)

    def act(self, name):
        self._check_stopped()
        self.attempted.append(name)
        if self.count >= self.max_actions:
            self._stop("max_actions")
        self.count += 1
        if name == "move":
            front = self._front()
            if not self._passable(front):
                self._event("move", bump=True)
                self._stop("bump")
            self.pos = front
            self._event("move")
        elif name == "turn_left":
            self.dir = LEFT[self.dir]
            self._event("turn_left")
        elif name == "turn_right":
            self.dir = RIGHT[self.dir]
            self._event("turn_right")
        elif name == "attack":
            front = self._front()
            if front in self.monsters:
                self.monsters.discard(front)
                self._event("attack", tile={"at": [front[0], front[1]], "to": "."})
            else:
                self._event("attack", miss=True)
        elif name == "pick":
            if self.pos in self.coins:
                self.coins.discard(self.pos)
                self._event("pick", tile={"at": [self.pos[0], self.pos[1]], "to": "."})
            else:
                self._event("pick", miss=True)
        else:
            raise ValueError(f"알 수 없는 행동: {name}")

    # ---- 조회(행동 수를 쓰지 않는다) ----

    def front_is_clear(self):
        self._check_stopped()
        return self._passable(self._front())

    def front_is_monster(self):
        self._check_stopped()
        return self._front() in self.monsters

    def on_coin(self):
        self._check_stopped()
        return self.pos in self.coins

    def at_exit(self):
        self._check_stopped()
        return self.pos in self.exits

    def api(self):
        """플레이어 이름 공간에 넣을 함수 9개. 인자를 받지 않는다."""
        functions = {}

        def make_action(action):
            def function():
                self.act(action)

            return function

        for name in ACTIONS:
            functions[name] = make_action(name)
        for name in QUERIES:
            method = getattr(self, name)

            def make_query(m):
                def function():
                    return m()

                return function

            functions[name] = make_query(method)
        for name, function in functions.items():
            function.__name__ = name
            function.__qualname__ = name
        return functions

    def summary(self):
        return {
            "pos": [self.pos[0], self.pos[1]],
            "dir": self.dir,
            "actions": self.count,
            "max_actions": self.max_actions,
            "stop_reason": self.stop_reason,
            "coins": [self.total_coins - len(self.coins), self.total_coins],
            "monsters": [self.total_monsters - len(self.monsters), self.total_monsters],
        }


def replay(grid, actions):
    """서버 재적용. 목록을 max_actions + 1로 자르고, 행동이 아닌 이름에서 멈춘다."""
    world = World(grid)
    for name in list(actions)[: world.max_actions + 1]:
        if name not in ACTIONS:
            world.stop_reason = "invalid"
            break
        try:
            world.act(name)
        except Stop:
            break
    return world
