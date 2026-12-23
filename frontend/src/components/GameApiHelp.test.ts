// 게임 API 설명이 서버 게임 규칙과 같은 함수를 다룬다(M18 B-07)
import { describe, expect, it } from "vitest";
import gameRules from "../../../backend/src/play/sandbox/game.py?raw";
import { GAME_API } from "./GameApiHelp";

function tuple(name: string): string[] {
  const body = gameRules.match(new RegExp(`^${name} = \\(([^)]*)\\)`, "m"))?.[1] ?? "";
  return [...body.matchAll(/"(\w+)"/g)].map((m) => m[1]);
}

describe("게임 API 목록", () => {
  it("행동(ACTIONS)은 행동 수 1, 조회(QUERIES)는 0으로 같은 순서다", () => {
    const actions = tuple("ACTIONS");
    const queries = tuple("QUERIES");
    expect(actions.length).toBeGreaterThan(0);
    expect(queries.length).toBeGreaterThan(0);
    const names = (costs: boolean) => GAME_API.filter((f) => f.costs === costs).map((f) => f.name.replace("()", ""));
    expect(names(true)).toEqual(actions);
    expect(names(false)).toEqual(queries);
  });
});
