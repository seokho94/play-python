// 알림 표시 시간(M18 C-08)
import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Toast } from "./Toast";

describe("Toast", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("표시 시간 뒤 onClose를 한 번 부른다", () => {
    const onClose = vi.fn();
    render(<Toast message="저장하지 못했다" durationMs={3000} onClose={onClose} />);
    expect(screen.getByRole("status").textContent).toBe("저장하지 못했다");
    act(() => vi.advanceTimersByTime(2999));
    expect(onClose).not.toHaveBeenCalled();
    act(() => vi.advanceTimersByTime(1));
    expect(onClose).toHaveBeenCalledOnce();
  });

  it("표시 시간이 없으면 스스로 닫지 않는다", () => {
    const onClose = vi.fn();
    render(<Toast message="m" onClose={onClose} />);
    act(() => vi.advanceTimersByTime(60_000));
    expect(onClose).not.toHaveBeenCalled();
  });
});
