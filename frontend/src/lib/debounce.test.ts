import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { createDebouncer } from "./debounce";

describe("createDebouncer", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("마지막 값만 지연 후 한 번 보낸다", () => {
    const fn = vi.fn();
    const d = createDebouncer(fn, 1000);
    d.schedule("a");
    vi.advanceTimersByTime(500);
    d.schedule("b");
    vi.advanceTimersByTime(999);
    expect(fn).not.toHaveBeenCalled();
    vi.advanceTimersByTime(1);
    expect(fn).toHaveBeenCalledExactlyOnceWith("b");
  });

  it("flush는 대기 중인 값을 바로 보낸다", () => {
    const fn = vi.fn();
    const d = createDebouncer(fn, 1000);
    d.flush();
    expect(fn).not.toHaveBeenCalled();
    d.schedule("x");
    d.flush();
    expect(fn).toHaveBeenCalledExactlyOnceWith("x");
    vi.advanceTimersByTime(2000);
    expect(fn).toHaveBeenCalledTimes(1);
  });

  it("take는 값을 꺼내고 예약을 취소한다", () => {
    const fn = vi.fn();
    const d = createDebouncer(fn, 1000);
    d.schedule("y");
    expect(d.take()).toBe("y");
    expect(d.take()).toBeNull();
    vi.advanceTimersByTime(2000);
    expect(fn).not.toHaveBeenCalled();
  });

  it("cancel 후에는 보내지 않는다", () => {
    const fn = vi.fn();
    const d = createDebouncer(fn, 1000);
    d.schedule("z");
    d.cancel();
    vi.advanceTimersByTime(2000);
    expect(fn).not.toHaveBeenCalled();
    expect(d.pending()).toBe(false);
  });
});
