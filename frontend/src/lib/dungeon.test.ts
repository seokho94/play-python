// 던전 기록·문구(M15)
import { describe, expect, it } from "vitest";
import { result } from "../test/fixtures";
import { dungeonConditions, dungeonTitle, floorLine, efficiencyText, hiddenMapsText, roomRecord } from "./dungeon";

const FLOOR = { id: "dg02", number: 2, title: "문자의 미궁", boss_defeated: false, conquered: false, rooms_cleared: 3, rooms_total: 5 };

describe("던전 기록", () => {
  it.each([
    [false, 0, "none"],
    [true, 2, "cleared"],
    [true, 3, "perfect"],
    [false, 3, "perfect"],
  ] as const)("cleared=%s 별 %s → %s", (cleared, stars, record) => {
    expect(roomRecord(cleared, stars)).toBe(record);
  });

  it("성공 창 제목: 보스 > 완벽 > 클리어", () => {
    expect(dungeonTitle(result({ area: "dungeon", stars: 3 }))).toBe("완벽 클리어");
    expect(dungeonTitle(result({ area: "dungeon", stars: 2 }))).toBe("방 클리어");
    expect(dungeonTitle(result({ area: "dungeon", stars: 3, is_boss: true }))).toBe("보스 처치");
  });

  it("조건은 통과와 힌트 없이 두 가지", () => {
    expect(dungeonConditions(result({ hints_opened: 1 }))).toEqual([
      { label: "통과", ok: true },
      { label: "힌트 없이", ok: false },
    ]);
  });

  it("층 기록 한 줄: 정복 > 보스 처치 > 방 수", () => {
    expect(floorLine(FLOOR)).toBe("2층 방 3/5");
    expect(floorLine({ ...FLOOR, boss_defeated: true })).toBe("2층 보스 처치");
    expect(floorLine({ ...FLOOR, boss_defeated: true, conquered: true })).toBe("2층 정복");
  });

  it("숨은 맵 안내는 장 수만 알린다(M16)", () => {
    expect(hiddenMapsText(2)).toBe("숨은 맵 2장에서도 같은 코드로 통과해야 한다");
  });

  it("효율 문제 안내는 효율 문제일 때만(M17)", () => {
    expect(efficiencyText(true, 2)).toBe("큰 숨은 입력이 있다 · 시간 제한 2초. 느린 방법은 시간 안에 끝나지 않는다");
    expect(efficiencyText(false, 2)).toBeNull();
  });
});
