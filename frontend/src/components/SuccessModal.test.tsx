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
