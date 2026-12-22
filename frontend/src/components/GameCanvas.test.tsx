// 움직임 줄이기 설정에서 이동 보간을 끈다(M7 AC-07)
import { render } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { GameEvent, Grid } from "../api/types";
import { buildFrames } from "../game/frames";
import { GameCanvas } from "./GameCanvas";

const GRID: Grid = { map: "#####\n#S.E#\n#####\n", dir: "E", max_actions: 10 };
const EVENTS: GameEvent[] = [{ action: "move", pos: [2, 1], dir: "E", actions: 1 }];

function fakeContext() {
  // 그리기 호출은 모두 받아서 버린다
  const store: Record<string | symbol, unknown> = {};
  return new Proxy(store, {
    get: (target, key) => (key in target ? target[key] : () => undefined),
    set: (target, key, value) => {
      target[key] = value;
      return true;
    },
  });
}

function setup(reduce: boolean) {
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockImplementation(
    () => fakeContext() as unknown as CanvasRenderingContext2D,
  );
  vi.stubGlobal(
    "matchMedia",
    vi.fn((query: string) => ({ matches: reduce && query.includes("reduce"), media: query })),
  );
  return vi.spyOn(window, "requestAnimationFrame").mockImplementation(() => 1);
}

describe("GameCanvas 이동 보간", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it("보통은 앞 프레임에서 보간한다", () => {
    const raf = setup(false);
    const [first, second] = buildFrames(GRID, EVENTS);
    render(<GameCanvas frame={second} prev={first} durationMs={300} shake={false} />);
    expect(raf).toHaveBeenCalled();
  });

  it("움직임 줄이기 설정이면 보간하지 않는다", () => {
    const raf = setup(true);
    const [first, second] = buildFrames(GRID, EVENTS);
    render(<GameCanvas frame={second} prev={first} durationMs={300} shake={false} />);
    expect(raf).not.toHaveBeenCalled();
  });

  it("앞 프레임이 없으면(건너뛰기) 보간하지 않는다", () => {
    const raf = setup(false);
    const [, second] = buildFrames(GRID, EVENTS);
    render(<GameCanvas frame={second} shake={false} />);
    expect(raf).not.toHaveBeenCalled();
  });
});

describe("GameCanvas 크기(M12)", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it("부모보다 넓어지지 않고 맵 비율을 지킨다", () => {
    setup(true);
    const [first] = buildFrames(GRID, EVENTS);
    const { container } = render(<GameCanvas frame={first} shake={false} />);
    const canvas = container.querySelector("canvas") as HTMLCanvasElement;
    expect(canvas.style.maxWidth).toBe("100%");
    expect(canvas.style.aspectRatio).toBe("5 / 3");
    expect(canvas.style.height).toBe("");
  });
});
