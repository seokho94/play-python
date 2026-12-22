import { describe, expect, it } from "vitest";
import type { GameEvent, Grid } from "../api/types";
import { buildFrames, describeFrame, eventMessage, parseGrid } from "./frames";

const GRID: Grid = { map: "#####\n#SCM#\n#..E#\n#####\n", dir: "E", max_actions: 20 };

describe("parseGrid", () => {
  it("시작 칸을 바닥으로 바꾸고 위치를 기억한다", () => {
    const parsed = parseGrid(GRID);
    expect(parsed.start).toEqual([1, 1]);
    expect(parsed.tiles[1]).toEqual(["#", ".", "C", "M", "#"]);
    expect([parsed.width, parsed.height]).toEqual([5, 4]);
  });
});

describe("buildFrames", () => {
  const events: GameEvent[] = [
    { action: "move", pos: [2, 1], dir: "E", actions: 1 },
    { action: "pick", pos: [2, 1], dir: "E", actions: 2, tile: { at: [2, 1], to: "." } },
    { action: "attack", pos: [2, 1], dir: "E", actions: 3, tile: { at: [3, 1], to: "." } },
    { action: "turn_right", pos: [2, 1], dir: "S", actions: 4 },
    { action: "move", pos: [2, 1], dir: "S", actions: 5, bump: true },
  ];

  it("0번은 실행 전 상태, 이후 이벤트마다 한 프레임", () => {
    const frames = buildFrames(GRID, events);
    expect(frames).toHaveLength(6);
    expect(frames[0]).toMatchObject({ pos: [1, 1], dir: "E", actions: 0, event: null });
    expect(frames[1].pos).toEqual([2, 1]);
    expect(frames[4].dir).toBe("S");
  });

  it("줍기·처치는 칸을 바꾸고 앞 프레임은 바꾸지 않는다", () => {
    const frames = buildFrames(GRID, events);
    expect(frames[1].tiles[1][2]).toBe("C");
    expect(frames[2].tiles[1][2]).toBe(".");
    expect(frames[2].tiles[1][3]).toBe("M");
    expect(frames[3].tiles[1][3]).toBe(".");
  });

  it("이벤트가 없으면 처음 프레임 하나", () => {
    expect(buildFrames(GRID, [])).toHaveLength(1);
  });
});

describe("메시지와 요약", () => {
  it("부딪힘과 헛손질", () => {
    expect(eventMessage({ action: "move", pos: [0, 0], dir: "E", actions: 1, bump: true })).toBe("벽에 부딪혔다");
    expect(eventMessage({ action: "pick", pos: [0, 0], dir: "E", actions: 1, miss: true })).toBe("헛손질");
    expect(eventMessage(null)).toBeNull();
  });

  it("상태 요약", () => {
    const [first] = buildFrames(GRID, []);
    expect(describeFrame(first)).toBe("캐릭터 위치 (1, 1), 오른쪽을 본다. 남은 동전 1개, 남은 몬스터 1마리");
  });
});
