import type { Direction, GameEvent, Grid } from "../api/types";

/** 맵 칸 글자(서버 content/schema.py MAP_CHARS, sandbox/game.py와 같다). 시작 칸은 바닥으로 바꾼다 */
export const TILE = {
  wall: "#",
  floor: ".",
  start: "S",
  exit: "E",
  coin: "C",
  monster: "M",
} as const;

/** 1배속 재생에서 이벤트 하나의 시간 */
export const FRAME_MS = 300;

export type Tiles = string[][];

export interface Frame {
  pos: [number, number];
  dir: Direction;
  tiles: Tiles;
  actions: number;
  /** 이 프레임을 만든 이벤트. 처음 프레임은 null */
  event: GameEvent | null;
}

export interface ParsedGrid {
  width: number;
  height: number;
  tiles: Tiles;
  start: [number, number];
}

export function parseGrid(grid: Grid): ParsedGrid {
  const rows = grid.map.replace(/\n+$/, "").split("\n");
  let start: [number, number] = [0, 0];
  const tiles = rows.map((row, y) =>
    [...row].map((ch, x) => {
      if (ch === TILE.start) {
        start = [x, y];
        return TILE.floor;
      }
      return ch;
    }),
  );
  return { width: rows[0]?.length ?? 0, height: rows.length, tiles, start };
}

/** 이벤트 목록 → 프레임 목록. 0번은 실행 전 상태다. */
export function buildFrames(grid: Grid, events: GameEvent[]): Frame[] {
  const parsed = parseGrid(grid);
  const frames: Frame[] = [{ pos: parsed.start, dir: grid.dir, tiles: parsed.tiles, actions: 0, event: null }];
  for (const event of events) {
    const prev = frames[frames.length - 1];
    let tiles = prev.tiles;
    if (event.tile) {
      const [x, y] = event.tile.at;
      tiles = tiles.map((row) => [...row]);
      tiles[y][x] = event.tile.to;
    }
    frames.push({ pos: event.pos, dir: event.dir, tiles, actions: event.actions, event });
  }
  return frames;
}

// 모두 받침으로 끝나게 맞춰 뒤에 "을"을 붙인다
const DIR_LABEL: Record<Direction, string> = { N: "위쪽", E: "오른쪽", S: "아래쪽", W: "왼쪽" };

/** Canvas aria-label용 상태 요약 */
export function describeFrame(frame: Frame): string {
  const count = (ch: string) => frame.tiles.reduce((n, row) => n + row.filter((t) => t === ch).length, 0);
  return (
    `캐릭터 위치 (${frame.pos[0]}, ${frame.pos[1]}), ${DIR_LABEL[frame.dir]}을 본다. ` +
    `남은 동전 ${count(TILE.coin)}개, 남은 몬스터 ${count(TILE.monster)}마리`
  );
}

export function eventMessage(event: GameEvent | null): string | null {
  if (!event) return null;
  if (event.bump) return "벽에 부딪혔다";
  if (event.miss) return "헛손질";
  return null;
}
