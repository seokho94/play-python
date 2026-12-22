import { useEffect, useRef } from "react";
import { describeFrame, type Frame } from "../game/frames";

const MAX_CELL = 48;
const MAX_WIDTH = 432;
const MAX_HEIGHT = 320;

const COLORS = {
  floor: "#f6f8fa",
  wall: "#57606a",
  exit: "#2da44e",
  coin: "#d4a72c",
  monster: "#cf222e",
  hero: "#0969da",
  line: "#d0d7de",
};

export function cellSize(width: number, height: number): number {
  return Math.max(8, Math.min(MAX_CELL, Math.floor(MAX_WIDTH / width), Math.floor(MAX_HEIGHT / height)));
}

function drawFrame(ctx: CanvasRenderingContext2D, frame: Frame, cell: number) {
  const height = frame.tiles.length;
  const width = frame.tiles[0]?.length ?? 0;
  ctx.clearRect(0, 0, width * cell, height * cell);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const tile = frame.tiles[y][x];
      const px = x * cell;
      const py = y * cell;
      ctx.fillStyle = tile === "#" ? COLORS.wall : COLORS.floor;
      ctx.fillRect(px, py, cell, cell);
      ctx.strokeStyle = COLORS.line;
      ctx.strokeRect(px + 0.5, py + 0.5, cell - 1, cell - 1);
      if (tile === "E") {
        // 출구: 초록 문
        ctx.fillStyle = COLORS.exit;
        ctx.fillRect(px + cell * 0.25, py + cell * 0.15, cell * 0.5, cell * 0.7);
      } else if (tile === "C") {
        // 동전: 노란 원
        ctx.fillStyle = COLORS.coin;
        ctx.beginPath();
        ctx.arc(px + cell / 2, py + cell / 2, cell * 0.22, 0, Math.PI * 2);
        ctx.fill();
      } else if (tile === "M") {
        // 몬스터: 빨간 마름모
        ctx.fillStyle = COLORS.monster;
        ctx.beginPath();
        ctx.moveTo(px + cell / 2, py + cell * 0.12);
        ctx.lineTo(px + cell * 0.88, py + cell / 2);
        ctx.lineTo(px + cell / 2, py + cell * 0.88);
        ctx.lineTo(px + cell * 0.12, py + cell / 2);
        ctx.closePath();
        ctx.fill();
      }
    }
  }
  // 캐릭터: 바라보는 방향을 가리키는 파란 삼각형
  const cx = frame.pos[0] * cell + cell / 2;
  const cy = frame.pos[1] * cell + cell / 2;
  const r = cell * 0.36;
  const angle = { N: -Math.PI / 2, E: 0, S: Math.PI / 2, W: Math.PI }[frame.dir];
  ctx.fillStyle = COLORS.hero;
  ctx.beginPath();
  ctx.moveTo(cx + r * Math.cos(angle), cy + r * Math.sin(angle));
  ctx.lineTo(cx + r * Math.cos(angle + 2.4), cy + r * Math.sin(angle + 2.4));
  ctx.lineTo(cx + r * Math.cos(angle - 2.4), cy + r * Math.sin(angle - 2.4));
  ctx.closePath();
  ctx.fill();
}

export function GameCanvas({ frame, shake }: { frame: Frame; shake: boolean }) {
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
    drawFrame(ctx, frame, cell);
  }, [frame, cell, width, height]);

  return (
    <canvas
      ref={ref}
      className={shake ? "game-canvas shake" : "game-canvas"}
      style={{ width: width * cell, height: height * cell }}
      role="img"
      aria-label={describeFrame(frame)}
    />
  );
}
