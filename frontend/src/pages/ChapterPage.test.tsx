// 챕터 화면 스테이지 요약 카드: 상태별 큰 버튼(M9)
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import type { ChapterDetail } from "../api/types";
import { ChapterPage } from "./ChapterPage";

const DATA: ChapterDetail = {
  id: "ch01",
  position: 1,
  title: "첫 번째 주문",
  intro: "소개",
  locked: false,
  stages: [
    { id: "ch01-s01", title: "첫 인사", type: "quiz", goal: "목표 1", state: "cleared", best_stars: 2 },
    { id: "ch01-s02", title: "두 줄 주문", type: "quiz", goal: "목표 2", state: "open", best_stars: 0 },
    { id: "ch01-s03", title: "숫자", type: "quiz", goal: "목표 3", state: "locked", best_stars: 0 },
  ],
  lesson_topics: 0,
};

async function renderPage(data: ChapterDetail = DATA) {
  vi.spyOn(api, "chapter").mockResolvedValue(data);
  render(
    <MemoryRouter>
      <ChapterPage chapterId="ch01" />
    </MemoryRouter>,
  );
  await screen.findByRole("heading", { name: "1장 첫 번째 주문" });
}

describe("ChapterPage 요약 카드", () => {
  afterEach(() => vi.restoreAllMocks());

  it("처음에는 열린 스테이지를 고르고 '시작' 링크를 보여준다", async () => {
    await renderPage();
    const start = screen.getByRole("link", { name: "시작" });
    expect(start.getAttribute("href")).toBe("/stages/ch01-s02");
    expect(screen.getByText("아직 풀지 않았다")).toBeTruthy();
  });

  it("완료한 스테이지는 '다시 하기'와 최고 별점", async () => {
    await renderPage();
    fireEvent.click(screen.getByRole("button", { name: /첫 인사/ }));
    expect(screen.getByRole("link", { name: "다시 하기" }).getAttribute("href")).toBe("/stages/ch01-s01");
    expect(screen.getAllByLabelText("별 2개").length).toBeGreaterThan(0);
  });

  it("잠긴 스테이지는 꺼진 '잠김' 버튼과 이유", async () => {
    await renderPage();
    fireEvent.click(screen.getByRole("button", { name: /숫자/ }));
    const locked = screen.getByRole("button", { name: "잠김" }) as HTMLButtonElement;
    expect(locked.disabled).toBe(true);
    expect(screen.getByText(/앞 스테이지를 완료하면 열린다/)).toBeTruthy();
    expect(screen.queryByRole("link", { name: /시작|다시 하기/ })).toBeNull();
  });

  it("수업이 없으면 수업 카드가 없다(M21)", async () => {
    await renderPage();
    expect(screen.queryByText("수업 보기")).toBeNull();
  });

  it("수업 카드: 아직 안 풀었으면 주 버튼, 풀었으면 보조 버튼(M21)", async () => {
    const fresh = {
      ...DATA,
      lesson_topics: 4,
      stages: DATA.stages.map((s) => ({ ...s, state: s.state === "cleared" ? ("open" as const) : s.state, best_stars: 0 })),
    };
    await renderPage(fresh);
    const link = screen.getByRole("link", { name: /수업 보기/ });
    expect(link.getAttribute("href")).toBe("/chapters/ch01/lesson");
    expect(link.className).toContain("primary");
    expect(screen.getByText(/주제 4개/)).toBeTruthy();
  });

  it("수업 카드: 한 스테이지라도 풀었으면 보조 버튼(M21)", async () => {
    await renderPage({ ...DATA, lesson_topics: 3 });
    expect(screen.getByRole("link", { name: /수업 보기/ }).className).not.toContain("primary");
  });
});
