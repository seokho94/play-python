import { useEffect, useRef } from "react";
import type { Direction } from "../api/types";
import { FRAME_MS, TILE, describeFrame, type Frame } from "../game/frames";
import { PALETTE as P } from "../game/palette";

const MAX_CELL = 48;
const MAX_WIDTH = 432;
const MAX_HEIGHT = 320;
const MAX_TWEEN_MS = 250;

export function cellSize(width: number, height: number): number {
  return Math.max(8, Math.min(MAX_CELL, Math.floor(MAX_WIDTH / width), Math.floor(MAX_HEIGHT / height)));
}

function prefersReducedMotion(): boolean {
  return typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function drawFloor(ctx: CanvasRenderingContext2D, x: number, y: number, c: number) {
  ctx.fillStyle = P.floor;
  ctx.fillRect(x, y, c, c);
  ctx.strokeStyle = P.floorLine;
  ctx.lineWidth = 1;
  ctx.strokeRect(x + 0.5, y + 0.5, c - 1, c - 1);
}

function drawWall(ctx: CanvasRenderingContext2D, x: number, y: number, c: number) {
  // 위에서 내려다본 돌: 밝은 윗면, 어두운 아랫단
  ctx.fillStyle = P.wall;
  ctx.fillRect(x, y, c, c);
  ctx.fillStyle = P.wallShade;
  ctx.fillRect(x, y + c * 0.78, c, c * 0.22);
  ctx.fillStyle = P.wallTop;
  ctx.fillRect(x, y, c, Math.max(2, c * 0.1));
  ctx.strokeStyle = P.wallShade;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(x, y + c * 0.45 + 0.5);
  ctx.lineTo(x + c, y + c * 0.45 + 0.5);
  ctx.moveTo(x + c * 0.5 + 0.5, y + c * 0.1);
  ctx.lineTo(x + c * 0.5 + 0.5, y + c * 0.45);
  ctx.stroke();
}

function drawExit(ctx: CanvasRenderingContext2D, x: number, y: number, c: number) {
  // 아치 문과 은은한 빛
  const w = c * 0.56;
  const left = x + (c - w) / 2;
  const top = y + c * 0.18;
  const bottom = y + c * 0.88;
  ctx.save();
  ctx.shadowColor = P.exitGlow;
  ctx.shadowBlur = c * 0.35;
  ctx.fillStyle = P.exit;
  ctx.beginPath();
  ctx.moveTo(left, bottom);
  ctx.lineTo(left, top + w / 2);
  ctx.arc(left + w / 2, top + w / 2, w / 2, Math.PI, 0);
  ctx.lineTo(left + w, bottom);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
  ctx.fillStyle = P.floor;
  ctx.beginPath();
  ctx.arc(left + w * 0.72, top + w * 0.95, Math.max(1.5, c * 0.04), 0, Math.PI * 2);
  ctx.fill();
}

function drawCoin(ctx: CanvasRenderingContext2D, x: number, y: number, c: number) {
  const cx = x + c / 2;
  const cy = y + c / 2;
  const r = c * 0.22;
  ctx.fillStyle = P.coin;
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = P.coinShine;
  ctx.lineWidth = Math.max(1, c * 0.04);
  ctx.beginPath();
  ctx.arc(cx, cy, r * 0.62, Math.PI * 1.1, Math.PI * 1.6);
  ctx.stroke();
}

function drawMonster(ctx: CanvasRenderingContext2D, x: number, y: number, c: number) {
  // 붉은 슬라임: 둥근 윗부분, 평평한 바닥, 눈 두 개
  const left = x + c * 0.16;
  const right = x + c * 0.84;
  const bottom = y + c * 0.82;
  const top = y + c * 0.2;
  ctx.fillStyle = P.monster;
  ctx.beginPath();
  ctx.moveTo(left, bottom);
  ctx.bezierCurveTo(left, top - c * 0.05, right, top - c * 0.05, right, bottom);
  ctx.closePath();
  ctx.fill();
  for (const ex of [0.4, 0.6]) {
    ctx.fillStyle = P.monsterEye;
    ctx.beginPath();
    ctx.arc(x + c * ex, y + c * 0.52, c * 0.08, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = P.monsterPupil;
    ctx.beginPath();
    ctx.arc(x + c * ex, y + c * 0.54, c * 0.04, 0, Math.PI * 2);
    ctx.fill();
  }
}

const ANGLE: Record<Direction, number> = { N: -Math.PI / 2, E: 0, S: Math.PI / 2, W: Math.PI };

function drawHero(ctx: CanvasRenderingContext2D, cx: number, cy: number, dir: Direction, c: number) {
  // 하늘색 몸통과, 바라보는 방향을 가리키는 마법사 모자
  const angle = ANGLE[dir];
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  ctx.fillStyle = P.hero;
  ctx.strokeStyle = P.heroOutline;
  ctx.lineWidth = Math.max(1, c * 0.04);
  ctx.beginPath();
  ctx.arc(cx, cy, c * 0.26, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  const tip = c * 0.46;
  const base = c * 0.05;
  const half = c * 0.2;
  ctx.fillStyle = P.heroHat;
  ctx.beginPath();
  ctx.moveTo(cx + cos * tip, cy + sin * tip);
  ctx.lineTo(cx + cos * base - sin * half, cy + sin * base + cos * half);
  ctx.lineTo(cx + cos * base + sin * half, cy + sin * base - cos * half);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
}

function drawTile(ctx: CanvasRenderingContext2D, tile: string, px: number, py: number, c: number) {
  if (tile === TILE.wall) return drawWall(ctx, px, py, c);
  drawFloor(ctx, px, py, c);
  if (tile === TILE.exit) drawExit(ctx, px, py, c);
  else if (tile === TILE.coin) drawCoin(ctx, px, py, c);
  else if (tile === TILE.monster) drawMonster(ctx, px, py, c);
}

/** t(0~1): 이전 프레임 → 현재 프레임 보간 정도. prev가 없으면 현재 프레임만 그린다 */
function drawScene(ctx: CanvasRenderingContext2D, frame: Frame, prev: Frame | null, t: number, c: number) {
  const height = frame.tiles.length;
  const width = frame.tiles[0]?.length ?? 0;
  ctx.clearRect(0, 0, width * c, height * c);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const tile = frame.tiles[y][x];
      drawTile(ctx, tile, x * c, y * c, c);
      // 줍거나 물리친 칸은 흐려지며 사라진다
      const before = prev?.tiles[y][x];
      if (prev && before && before !== tile && t < 1) {
        ctx.save();
        ctx.globalAlpha = 1 - t;
        drawTile(ctx, before, x * c, y * c, c);
        ctx.restore();
      }
    }
  }
  const from = prev ? prev.pos : frame.pos;
  const hx = from[0] + (frame.pos[0] - from[0]) * t;
  const hy = from[1] + (frame.pos[1] - from[1]) * t;
  drawHero(ctx, hx * c + c / 2, hy * c + c / 2, frame.dir, c);
}

interface Props {
  frame: Frame;
  /** 재생 중 바로 앞 프레임. 있으면 이동을 보간한다 */
  prev?: Frame | null;
  durationMs?: number;
  shake: boolean;
}

export function GameCanvas({ frame, prev = null, durationMs = FRAME_MS, shake }: Props) {
  const ref = useRef<HTMLCanvasElement>(null);
  const height = frame.tiles.length;
  const width = frame.tiles[0]?.length ?? 0;
  const cell = cellSize(width, height);

  useEffect(() => {
    const canvas = ref.current;
    // jsdom은 Canvas를 지원하지 않는다(getContext가 null)
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    const ratio = window.devicePixelRatio || 1;
    canvas.width = width * cell * ratio;
    canvas.height = height * cell * ratio;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);

    if (!prev || prefersReducedMotion()) {
      drawScene(ctx, frame, null, 1, cell);
      return;
    }
    const total = Math.min(MAX_TWEEN_MS, durationMs * 0.85);
    const start = performance.now();
    let handle = 0;
    const step = (now: number) => {
      const t = Math.min(1, (now - start) / total);
      // 끝에서 천천히 멈춘다
      const eased = 1 - (1 - t) * (1 - t);
      drawScene(ctx, frame, prev, eased, cell);
      if (t < 1) handle = requestAnimationFrame(step);
    };
    handle = requestAnimationFrame(step);
    return () => cancelAnimationFrame(handle);
  }, [frame, prev, durationMs, cell, width, height]);

  return (
    <canvas
      ref={ref}
      className={shake ? "game-canvas shake" : "game-canvas"}
      // 좁은 화면에서 부모 폭에 맞춰 비율을 지키며 줄어든다(M12)
      style={{ width: width * cell, maxWidth: "100%", aspectRatio: `${width} / ${height}` }}
      role="img"
      aria-label={describeFrame(frame)}
    />
  );
}
