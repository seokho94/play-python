import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import type { ChaptersResponse } from "../api/types";
import { ChapterListPage } from "./ChapterListPage";

const DATA: ChaptersResponse = {
  user: { display_name: "게스트" },
  total_stars: 3,
  dungeon: { rooms_total: 30, rooms_cleared: 2, bosses_total: 6, bosses_defeated: 0 },
  continue_stage_id: "ch01-s02",
  continue_stage_title: "이름표 만들기",
  chapters: [
    { id: "ch01", title: "첫 번째 주문", locked: false, stage_count: 3, cleared_count: 1, stars: 3, max_stars: 9 },
    { id: "ch02", title: "값과 변수", locked: true, stage_count: 5, cleared_count: 0, stars: 0, max_stars: 15 },
  ],
};

describe("ChapterListPage", () => {
  afterEach(() => vi.restoreAllMocks());

  it("잠긴 챕터는 링크가 아니고, 열린 챕터만 링크다", async () => {
    vi.spyOn(api, "chapters").mockResolvedValue(DATA);
    render(
      <MemoryRouter>
        <ChapterListPage />
      </MemoryRouter>,
    );
    expect(await screen.findByText("이어서 하기: 이름표 만들기 →")).toBeTruthy();
    const links = screen.getAllByRole("link");
    // 열린 챕터 하나와 던전 카드(M15)
    expect(links.map((a) => a.getAttribute("href"))).toEqual(["/chapters/ch01", "/dungeon"]);
    const locked = screen.getByText("값과 변수").closest(".chapter-card");
    expect(locked?.tagName).toBe("DIV");
    expect(locked?.getAttribute("aria-disabled")).toBe("true");
  });

  it("던전 카드는 기록을 보여주고 던전으로 간다(M15)", async () => {
    vi.spyOn(api, "chapters").mockResolvedValue(DATA);
    render(
      <MemoryRouter>
        <ChapterListPage />
      </MemoryRouter>,
    );
    const card = (await screen.findByText("던전")).closest(".dungeon-card") as HTMLElement;
    expect(card.textContent).toContain("방 2/30 · 보스 0/6");
    expect(screen.getByRole("link", { name: /던전으로/ }).getAttribute("href")).toBe("/dungeon");
  });

  it("던전 방이 없으면 던전 카드를 숨긴다", async () => {
    vi.spyOn(api, "chapters").mockResolvedValue({
      ...DATA,
      dungeon: { rooms_total: 0, rooms_cleared: 0, bosses_total: 0, bosses_defeated: 0 },
    });
    render(
      <MemoryRouter>
        <ChapterListPage />
      </MemoryRouter>,
    );
    await screen.findByText("첫 번째 주문");
    expect(screen.queryByText("던전으로")).toBeNull();
  });

  it("이어서 할 스테이지가 없으면 버튼을 숨긴다", async () => {
    vi.spyOn(api, "chapters").mockResolvedValue({ ...DATA, continue_stage_id: null, continue_stage_title: null });
    render(
      <MemoryRouter>
        <ChapterListPage />
      </MemoryRouter>,
    );
    await screen.findByText("첫 번째 주문");
    expect(screen.queryByText(/이어서 하기/)).toBeNull();
  });
});
