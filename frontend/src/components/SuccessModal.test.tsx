import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { result } from "../test/fixtures";
import { SuccessModal } from "./SuccessModal";

describe("SuccessModal", () => {
  it("버튼과 Esc가 각각 동작한다", () => {
    const onNext = vi.fn();
    const onRetry = vi.fn();
    render(<SuccessModal result={result()} nextLabel="다음 스테이지 →" onNext={onNext} onRetry={onRetry} />);
    fireEvent.click(screen.getByRole("button", { name: "다음 스테이지 →" }));
    expect(onNext).toHaveBeenCalledOnce();
    fireEvent.click(screen.getByRole("button", { name: "다시 하기" }));
    fireEvent.keyDown(window, { key: "Escape" });
    expect(onRetry).toHaveBeenCalledTimes(2);
  });

  it("던전 방: 기록 이름, 조건 두 줄, 층 지도로·다음 방(M15)", () => {
    const onNext = vi.fn();
    const onFloor = vi.fn();
    const floor = { id: "dg01", number: 1, title: "지하 서고", boss_defeated: false, conquered: false, rooms_cleared: 2, rooms_total: 5 };
    render(
      <SuccessModal
        result={result({ area: "dungeon", stars: 3, floor })}
        nextLabel="다음 방 →"
        onNext={onNext}
        onRetry={vi.fn()}
        onFloor={onFloor}
      />,
    );
    expect(screen.getByRole("heading", { name: "완벽 클리어" })).toBeTruthy();
    expect(screen.getAllByRole("listitem").map((li) => li.textContent?.trim())).toEqual(["통과", "힌트 없이"]);
    expect(screen.getByText("1층 방 2/5")).toBeTruthy();
    expect(screen.queryByLabelText(/별/)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "층 지도로" }));
    fireEvent.click(screen.getByRole("button", { name: "다음 방 →" }));
    expect(onFloor).toHaveBeenCalledOnce();
    expect(onNext).toHaveBeenCalledOnce();
  });

  it("던전 보스: 보스 처치와 층 정복을 알린다(M15)", () => {
    const floor = { id: "dg01", number: 1, title: "지하 서고", boss_defeated: true, conquered: true, rooms_cleared: 5, rooms_total: 5 };
    render(
      <SuccessModal
        result={result({ area: "dungeon", is_boss: true, stars: 2, hints_opened: 1, floor })}
        nextLabel="던전 지도로"
        onNext={vi.fn()}
        onRetry={vi.fn()}
        onFloor={vi.fn()}
      />,
    );
    expect(screen.getByRole("heading", { name: "보스 처치" })).toBeTruthy();
    expect(screen.getByText("클리어")).toBeTruthy();
    expect(screen.getByText("1층 정복")).toBeTruthy();
  });

  it("이번 별점과 최고 별점이 다르면 최고 별점을 함께 보여준다", () => {
    render(
      <SuccessModal
        result={result({ stars: 1, hints_opened: 1, progress: { cleared: true, best_stars: 3 } })}
        nextLabel="처음으로"
        onNext={vi.fn()}
        onRetry={vi.fn()}
      />,
    );
    expect(screen.getByText("최고 별점 ★3")).toBeTruthy();
    expect(screen.getByLabelText("별 1개")).toBeTruthy();
  });
});
