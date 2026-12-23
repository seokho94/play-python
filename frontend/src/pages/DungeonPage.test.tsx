// S07 던전 지도(M15)
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import type { DungeonResponse } from "../api/types";
import { DungeonPage } from "./DungeonPage";

const floor = (n: number, extra: Partial<DungeonResponse["floors"][number]> = {}) => ({
  id: `dg0${n}`,
  number: n,
  title: `${n}층 이름`,
  intro: "소개",
  recommended_chapter: n * 2,
  rooms_total: 5,
  rooms_cleared: 0,
  rooms_perfect: 0,
  boss_defeated: false,
  conquered: false,
  ...extra,
});

const DATA: DungeonResponse = {
  summary: { rooms_total: 15, rooms_cleared: 7, bosses_total: 3, bosses_defeated: 1 },
  floors: [
    floor(1, { rooms_cleared: 5, rooms_perfect: 5, boss_defeated: true, conquered: true }),
    floor(2, { rooms_cleared: 2, rooms_perfect: 1 }),
    floor(3),
  ],
};

describe("DungeonPage", () => {
  afterEach(() => vi.restoreAllMocks());

  it("층은 모두 링크이고 권장 진도·진행·배지를 보여준다", async () => {
    vi.spyOn(api, "dungeon").mockResolvedValue(DATA);
    render(
      <MemoryRouter>
        <DungeonPage />
      </MemoryRouter>,
    );
    expect(await screen.findByText("1층 이름")).toBeTruthy();
    const floorLinks = screen.getAllByRole("link").filter((a) => a.getAttribute("href")?.startsWith("/dungeon/"));
    expect(floorLinks.map((a) => a.getAttribute("href"))).toEqual(["/dungeon/dg01", "/dungeon/dg02", "/dungeon/dg03"]);
    expect(screen.getByText("권장: 학교 4장 이후")).toBeTruthy();
    expect(screen.getByText("정복")).toBeTruthy();
    expect(screen.getByLabelText("던전 기록").textContent).toContain("방 7/15 · 완벽 6 · 보스 1/3 · 정복 1층");
  });
});
