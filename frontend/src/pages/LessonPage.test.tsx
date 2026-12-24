// S10 수업(M21)
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import type { LessonResponse } from "../api/types";
import { runResult } from "../test/fixtures";
import { LESSON_TITLE, LessonPage } from "./LessonPage";

const DATA: LessonResponse = {
  chapter_id: "ch01",
  chapter_position: 1,
  chapter_title: "첫 번째 주문",
  sections: [
    { title: "화면에 출력하기", body: "`print()`는 값을 보여준다.", example: 'print("안녕")\n' },
    { title: "주석", body: "`#` 뒤는 실행되지 않는다.", example: "print(x)\n" },
    { title: "설명만", body: "예제가 없는 주제.", example: null },
  ],
  first_stage_id: "ch01-s01a",
};

async function renderPage() {
  vi.spyOn(api, "lesson").mockResolvedValue(DATA);
  render(
    <MemoryRouter>
      <LessonPage chapterId="ch01" />
    </MemoryRouter>,
  );
  await screen.findByRole("heading", { name: LESSON_TITLE });
}

const topic = (n: number) => screen.getAllByRole("listitem")[n];

describe("LessonPage", () => {
  afterEach(() => vi.restoreAllMocks());

  it("주제·예제·첫 스테이지 링크", async () => {
    await renderPage();
    expect(screen.getByRole("heading", { name: "1. 화면에 출력하기" })).toBeTruthy();
    expect(screen.getByText("1장 첫 번째 주문")).toBeTruthy();
    // 예제가 없는 주제에는 실행 버튼이 없다
    expect(within(topic(2)).queryByRole("button", { name: /실행/ })).toBeNull();
    expect(document.querySelectorAll(".lesson-example")).toHaveLength(2);
    expect(screen.getByRole("link", { name: /첫 스테이지로/ }).getAttribute("href")).toBe("/stages/ch01-s01a");
    expect(screen.getAllByRole("link", { name: /챕터로/ })[0].getAttribute("href")).toBe("/chapters/ch01");
  });

  it("예제를 실행하면 그 예제 아래에 출력이 보인다", async () => {
    const run = vi.spyOn(api, "lessonRun").mockResolvedValue(runResult({ stdout: "안녕\n" }));
    await renderPage();
    fireEvent.click(within(topic(0)).getByRole("button", { name: /실행/ }));
    await waitFor(() => expect(run).toHaveBeenCalledWith("ch01", 'print("안녕")'));
    expect(await within(topic(0)).findByLabelText("실행 결과")).toBeTruthy();
    expect(within(topic(1)).queryByLabelText("실행 결과")).toBeNull();
  });

  it("에러는 해설로 보여준다", async () => {
    vi.spyOn(api, "lessonRun").mockResolvedValue(
      runResult({
        status: "error",
        stdout: "",
        error: { type: "NameError", message: "name 'x' is not defined", line: 1 },
        error_guide: { key: "NameError", title: "이름을 찾을 수 없다", explain: "설명", hint: "힌트" },
      }),
    );
    await renderPage();
    fireEvent.click(within(topic(1)).getByRole("button", { name: /실행/ }));
    expect(await within(topic(1)).findByText("이름을 찾을 수 없다")).toBeTruthy();
    expect(within(topic(1)).getByText(/NameError/)).toBeTruthy();
  });
});
