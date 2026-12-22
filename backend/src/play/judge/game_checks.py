"""게임 상태 판정(FR-JDG-04, M3 정의서 4.3절). 서버 재적용 결과만 본다."""

from play.content.schema import GameCheck
from play.sandbox.game import World


def stop_message(world: World) -> str | None:
    x, y = world.pos
    match world.stop_reason:
        case "bump":
            return f"벽에 부딪혀 멈췄다(현재 위치 ({x}, {y}))"
        case "max_actions":
            return f"행동 수 {world.max_actions}을 넘었다"
        case "invalid":
            return "알 수 없는 행동이 있다"
        case None:
            return None
        case other:
            return f"게임이 멈췄다({other})"


def evaluate(check: GameCheck, world: World) -> tuple[bool, str]:
    stopped = stop_message(world)
    if stopped is not None:
        return False, stopped
    x, y = world.pos
    if check.goal == "reach_exit":
        if world.pos in world.exits:
            return True, "출구에 도착했다"
        return False, f"출구에 도착하지 못했다(현재 위치 ({x}, {y}))"
    if check.goal == "collect_all":
        got = world.total_coins - len(world.coins)
        if not world.coins:
            return True, f"동전 {got}/{world.total_coins}개를 모두 주웠다"
        return False, f"동전 {got}/{world.total_coins}개를 주웠다"
    beaten = world.total_monsters - len(world.monsters)
    if not world.monsters:
        return True, f"몬스터 {beaten}/{world.total_monsters}마리를 모두 물리쳤다"
    return False, f"몬스터 {beaten}/{world.total_monsters}마리를 물리쳤다"
