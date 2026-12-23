// 로딩 표시 지연(M13)
import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { LOADING_DELAY_MS, LOADING_TEXT, Loading } from "./LoadState";

describe("Loading", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("0.3초 안에는 글자를 보이지 않는다", () => {
    const { container, unmount } = render(<Loading />);
    act(() => vi.advanceTimersByTime(LOADING_DELAY_MS - 1));
    expect(screen.queryByText(LOADING_TEXT)).toBeNull();
    expect(container.querySelector("[aria-busy='true']")).not.toBeNull();
    unmount();
  });

  it("0.3초가 지나면 글자를 보인다", () => {
    render(<Loading />);
    act(() => vi.advanceTimersByTime(LOADING_DELAY_MS));
    expect(screen.getByText(LOADING_TEXT)).toBeTruthy();
  });

  it("먼저 사라지면 타이머를 남기지 않는다", () => {
    const { unmount } = render(<Loading />);
    unmount();
    expect(vi.getTimerCount()).toBe(0);
  });
});
