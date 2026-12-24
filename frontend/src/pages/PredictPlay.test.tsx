// S09 예측 스테이지(M20 AC-09 화면 부분)
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { answerResult, predictStage, runResult } from "../test/fixtures";
import { QUESTION, RIGHT_MESSAGE, WRONG_MESSAGE } from "./PredictPlay";
import { StagePage } from "./StagePage";

async function renderPredict() {
  vi.spyOn(api, "stage").mockResolvedValue(predictStage());
  render(
    <MemoryRouter>
      <StagePage stageId="ch01-s01" />
    </MemoryRouter>,
  );
  await screen.findByText(QUESTION);
}

const choice = (n: number) => screen.getAllByRole("button").filter((b) => b.classList.contains("choice"))[n];
const button = (name: string) => screen.getByRole("button", { name });

describe("PredictPlay", () => {
  beforeEach(() => {
    vi.spyOn(api, "submissions").mockResolvedValue({ submissions: [] });
  });
  afterEach(() => vi.restoreAllMocks());

  it("답하기 전에는 코드가 잠겨 있고 실행·제출 버튼이 없다", async () => {
    await renderPredict();
    expect(document.querySelector(".code-editor.read-only")).not.toBeNull();
    expect(document.querySelector(".cm-content")?.getAttribute("contenteditable")).toBe("false");
    expect(screen.queryByRole("button", { name: /^실행/ })).toBeNull();
    expect(screen.queryByRole("button", { name: /^제출/ })).toBeNull();
    expect(screen.getAllByRole("listitem").length).toBeGreaterThanOrEqual(3);
    expect(button("답하기")).toHaveProperty("disabled", true);
  });

  it("틀리면 정답을 알려주지 않고 고른 답만 끈다", async () => {
    const answer = vi.spyOn(api, "answer").mockResolvedValue(
      answerResult({ correct: false, stars: 0, output: null, explain: null, progress: { cleared: false, best_stars: 0 } }),
    );
    await renderPredict();
    fireEvent.click(choice(1));
    expect(choice(1).getAttribute("aria-pressed")).toBe("true");
    fireEvent.click(button("답하기"));
    expect(await screen.findByText(WRONG_MESSAGE)).toBeTruthy();
    expect(answer).toHaveBeenCalledWith("ch01-s01", 1);
    expect(choice(1)).toHaveProperty("disabled", true);
    expect(within(choice(1)).getByText("이미 고른 답")).toBeTruthy();
    expect(choice(0)).toHaveProperty("disabled", false);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.queryByText(RIGHT_MESSAGE)).toBeNull();
  });

  it("맞히면 성공 창(조건 세 줄), 창을 닫으면 설명·실제 출력·실행해 보기", async () => {
    vi.spyOn(api, "answer").mockResolvedValue(answerResult({ first_try: false, stars: 2 }));
    const run = vi.spyOn(api, "run").mockResolvedValue(runResult({ stdout: "바꿈\n" }));
    await renderPredict();
    fireEvent.click(choice(0));
    fireEvent.click(button("답하기"));
    const dialog = await screen.findByRole("dialog");
    const items = within(dialog)
      .getAllByRole("listitem")
      .map((li) => [li.textContent?.trim(), li.className]);
    expect(items).toEqual([
      ["맞힘", "pass"],
      ["힌트 없이", "pass"],
      ["첫 답에 맞힘", "fail"],
    ]);
    fireEvent.click(within(dialog).getByRole("button", { name: "다시 하기" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.getByText(RIGHT_MESSAGE)).toBeTruthy();
    expect(screen.getByText(/포함하지 않으므로/)).toBeTruthy();
    expect(choice(0).classList.contains("correct")).toBe(true);

    fireEvent.click(button("코드 바꿔 실행해 보기"));
    expect(document.querySelector(".code-editor.read-only")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: /^실행/ }));
    await waitFor(() => expect(run).toHaveBeenCalledWith("ch01-s01", predictStage().starter_code));
    expect(await screen.findByText("바꿈")).toBeTruthy();
  });

  it("다시 풀기는 선택을 비운다", async () => {
    vi.spyOn(api, "answer").mockResolvedValue(answerResult());
    await renderPredict();
    fireEvent.click(choice(0));
    fireEvent.click(button("답하기"));
    fireEvent.click(await screen.findByRole("button", { name: "다시 하기" }));
    fireEvent.click(button("다시 풀기"));
    expect(screen.queryByText(RIGHT_MESSAGE)).toBeNull();
    expect(choice(0)).toHaveProperty("disabled", false);
    expect(button("답하기")).toHaveProperty("disabled", true);
  });
});
