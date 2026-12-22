import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { GameEvent, GameSummary, Grid } from "../api/types";
import { FRAME_MS, GamePanel } from "./GamePanel";

const GRID: Grid = { map: "######\n#S...#\n######\n", dir: "E", max_actions: 10 };
const EVENTS: GameEvent[] = [
  { action: "move", pos: [2, 1], dir: "E", actions: 1 },
  { action: "move", pos: [3, 1], dir: "E", actions: 2 },
  { action: "move", pos: [4, 1], dir: "E", actions: 3 },
  { action: "move", pos: [4, 1], dir: "E", actions: 4, bump: true },
];
const SUMMARY: GameSummary = {
  pos: [4, 1],
  dir: "E",
  actions: 4,
  max_actions: 10,
  stop_reason: "bump",
  coins: [0, 0],
  monsters: [0, 0],
};

const counter = () => screen.getByLabelText("현재 이벤트").textContent;
const tick = (ms: number) => act(() => vi.advanceTimersByTime(ms));

describe("GamePanel", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("결과가 없으면 초기 상태만 보여주고 조작이 꺼져 있다", () => {
    render(<GamePanel grid={GRID} events={null} game={null} />);
    expect(counter()).toBe("0/0");
    expect((screen.getByRole("button", { name: /끝으로/ }) as HTMLButtonElement).disabled).toBe(true);
    expect(screen.getByRole("img").getAttribute("aria-label")).toContain("(1, 1)");
  });

  it("자동 재생하고 끝나면 onFinished를 한 번 부른다", () => {
    const onFinished = vi.fn();
    render(<GamePanel grid={GRID} events={EVENTS} game={SUMMARY} onFinished={onFinished} />);
    expect(counter()).toBe("0/4");
    tick(FRAME_MS);
    expect(counter()).toBe("1/4");
    tick(FRAME_MS * 3);
    expect(counter()).toBe("4/4");
    expect(onFinished).toHaveBeenCalledOnce();
    expect(screen.getByRole("status").textContent).toBe("벽에 부딪혔다");
    tick(FRAME_MS * 5);
    expect(onFinished).toHaveBeenCalledOnce();
  });

  it("일시정지하면 멈추고, 처음부터는 0으로 돌아가 다시 재생한다", () => {
    render(<GamePanel grid={GRID} events={EVENTS} game={SUMMARY} />);
    tick(FRAME_MS);
    fireEvent.click(screen.getByRole("button", { name: /일시정지/ }));
    tick(FRAME_MS * 3);
    expect(counter()).toBe("1/4");
    fireEvent.click(screen.getByRole("button", { name: /처음부터/ }));
    expect(counter()).toBe("0/4");
    tick(FRAME_MS);
    expect(counter()).toBe("1/4");
  });

  it("끝으로는 바로 마지막 프레임과 완료 콜백", () => {
    const onFinished = vi.fn();
    render(<GamePanel grid={GRID} events={EVENTS} game={SUMMARY} onFinished={onFinished} />);
    fireEvent.click(screen.getByRole("button", { name: /끝으로/ }));
    expect(counter()).toBe("4/4");
    expect(onFinished).toHaveBeenCalledOnce();
  });

  it("4배속은 이벤트 간격이 1/4이다", () => {
    render(<GamePanel grid={GRID} events={EVENTS} game={SUMMARY} />);
    fireEvent.click(screen.getByRole("button", { name: "4x" }));
    tick(FRAME_MS / 4);
    expect(counter()).toBe("1/4");
    expect(screen.getByRole("button", { name: "4x" }).getAttribute("aria-pressed")).toBe("true");
  });

  it("행동 수 초과를 마지막에 알린다", () => {
    const events: GameEvent[] = [{ action: "turn_left", pos: [1, 1], dir: "N", actions: 1 }];
    render(
      <GamePanel
        grid={{ ...GRID, max_actions: 1 }}
        events={events}
        game={{ ...SUMMARY, stop_reason: "max_actions", max_actions: 1, actions: 1 }}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: /끝으로/ }));
    expect(screen.getByRole("status").textContent).toBe("행동 수 1을 넘었다");
  });
});
