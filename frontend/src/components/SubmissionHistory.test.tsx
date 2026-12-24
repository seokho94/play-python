// 내 제출 기록 카드(M5, FR-ACC-03)
import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import type { SubmissionRecord } from "../api/types";
import { NO_SUBMISSIONS, SubmissionHistory, formatTime } from "./SubmissionHistory";

const RECORDS: SubmissionRecord[] = [
  { id: 2, created_at: "2026-12-23T01:02:00", passed: true, stars: 2, status: "ok", code: "print(1)" },
  { id: 1, created_at: "2026-12-23T01:00:00", passed: false, stars: 0, status: "error", code: "print(" },
];

describe("SubmissionHistory", () => {
  afterEach(() => vi.restoreAllMocks());

  it("기록이 없으면 안내", async () => {
    vi.spyOn(api, "submissions").mockResolvedValue({ submissions: [] });
    render(<SubmissionHistory stageId="ch01-s01" version={0} />);
    expect(await screen.findByText(NO_SUBMISSIONS)).toBeTruthy();
  });

  it("통과·실패와 별을 보여주고 코드를 펼친다", async () => {
    vi.spyOn(api, "submissions").mockResolvedValue({ submissions: RECORDS });
    render(<SubmissionHistory stageId="ch01-s01" version={0} />);
    expect(await screen.findByText("통과")).toBeTruthy();
    expect(screen.getByText("실패")).toBeTruthy();
    expect(screen.getByRole("img", { name: /별 2/ })).toBeTruthy();
    const buttons = screen.getAllByRole("button", { name: "코드 보기" });
    fireEvent.click(buttons[1]);
    expect(screen.getByText("print(")).toBeTruthy();
    expect(screen.getByRole("button", { name: "코드 닫기" }).getAttribute("aria-expanded")).toBe("true");
  });

  it("예측 스테이지 기록은 코드 대신 고른 번호(M20)", async () => {
    vi.spyOn(api, "submissions").mockResolvedValue({
      submissions: [
        { id: 2, created_at: "2026-12-24T01:02:00", passed: true, stars: 2, status: "ok", code: "x", choice: 0 },
        { id: 1, created_at: "2026-12-24T01:00:00", passed: false, stars: 0, status: "ok", code: "x", choice: 2 },
      ],
    });
    render(<SubmissionHistory stageId="ch01-s01" version={0} />);
    expect(await screen.findByText("1번 선택")).toBeTruthy();
    expect(screen.getByText("3번 선택")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "코드 보기" })).toBeNull();
  });

  it("version이 바뀌면 다시 읽는다", async () => {
    const spy = vi.spyOn(api, "submissions").mockResolvedValue({ submissions: [] });
    const { rerender } = render(<SubmissionHistory stageId="ch01-s01" version={0} />);
    await screen.findByText(NO_SUBMISSIONS);
    rerender(<SubmissionHistory stageId="ch01-s01" version={1} />);
    await vi.waitFor(() => expect(spy).toHaveBeenCalledTimes(2));
  });

  it("읽기 실패는 문구로", async () => {
    vi.spyOn(api, "submissions").mockRejectedValue(new Error("x"));
    render(<SubmissionHistory stageId="ch01-s01" version={0} />);
    expect(await screen.findByText("서버에 연결하지 못했다")).toBeTruthy();
  });

  it("서버 시각은 UTC로 읽는다", () => {
    const local = new Date(Date.UTC(2026, 11, 23, 1, 2));
    const pad = (n: number) => String(n).padStart(2, "0");
    const expected = `${local.getMonth() + 1}/${local.getDate()} ${pad(local.getHours())}:${pad(local.getMinutes())}`;
    expect(formatTime("2026-12-23T01:02:00")).toBe(expected);
    expect(formatTime("2026-12-23T01:02:00Z")).toBe(expected);
    expect(formatTime("엉망")).toBe("엉망");
  });
});
