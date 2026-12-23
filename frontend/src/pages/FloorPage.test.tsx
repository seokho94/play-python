// S08 던전 층(M15)
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import type { FloorDetail } from "../api/types";
import { FloorPage } from "./FloorPage";

const room = (n: number, extra: Partial<FloorDetail["rooms"][number]> = {}) => ({
  id: `dg01-r0${n}`,
  title: `방 ${n}`,
  type: "quiz",
  goal: `목표 ${n}`,
  is_boss: false,
  state: "open" as const,
  perfect: false,
  ...extra,
});

const DATA: FloorDetail = {
  id: "dg01",
  number: 1,
  title: "지하 서고",
  intro: "소개",
  recommended_chapter: 3,
  rooms: [
    room(1, { state: "cleared", perfect: true }),
    room(2, { state: "cleared" }),
    room(3),
    room(4),
    room(5, { title: "봉인 수식", is_boss: true, state: "locked" }),
  ],
};

async function renderPage() {
  vi.spyOn(api, "floor").mockResolvedValue(DATA);
  render(
    <MemoryRouter>
      <FloorPage floorId="dg01" />
    </MemoryRouter>,
  );
  await screen.findByText("1층 지하 서고");
}

describe("FloorPage", () => {
  afterEach(() => vi.restoreAllMocks());

  it("방 상태: 완벽·클리어·열림·보스 잠김, 처음엔 열린 방을 고른다", async () => {
    await renderPage();
    const nodes = screen.getAllByRole("button", { pressed: false }).concat(screen.getAllByRole("button", { pressed: true }));
    expect(nodes.length).toBe(5);
    expect(screen.getByText("완벽")).toBeTruthy();
    expect(screen.getByText("보스")).toBeTruthy();
    expect(screen.getByRole("link", { name: /도전/ }).getAttribute("href")).toBe("/stages/dg01-r03");
  });

  it("잠긴 보스를 고르면 열리는 조건과 꺼진 버튼", async () => {
    await renderPage();
    fireEvent.click(screen.getByRole("button", { name: /보스/ }));
    expect(screen.getByText(/일반 방 4개를 클리어하면 열린다/)).toBeTruthy();
    // 제목 접두어 대신 보스 배지(M18 A-02): 노드의 "보스"와 요약 카드의 배지
    expect(screen.getByRole("heading", { name: /봉인 수식/ }).querySelector(".badge.boss")?.textContent).toBe("보스");
    expect((screen.getByRole("button", { name: "잠김" }) as HTMLButtonElement).disabled).toBe(true);
  });

  it("클리어한 방은 다시 도전, 힌트를 썼으면 완벽 안내", async () => {
    await renderPage();
    fireEvent.click(screen.getByRole("button", { name: /방 2/ }));
    expect(screen.getByText(/클리어\(힌트 사용\)/)).toBeTruthy();
    expect(screen.getByRole("link", { name: /다시 도전/ }).getAttribute("href")).toBe("/stages/dg01-r02");
  });
});
