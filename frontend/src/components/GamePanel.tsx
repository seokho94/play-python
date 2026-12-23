import { useEffect, useMemo, useRef, useState } from "react";
import type { GameEvent, GameSummary, Grid } from "../api/types";
import { FRAME_MS, buildFrames, eventMessage } from "../game/frames";
import { GameCanvas } from "./GameCanvas";
import { Button } from "./Button";

export { FRAME_MS };
const SPEEDS = [1, 2, 4] as const;

interface Props {
  grid: Grid;
  /** 실행 결과가 없으면 null(맵 초기 상태만 보여준다). 결과마다 key를 바꿔 다시 만든다. */
  events: GameEvent[] | null;
  game: GameSummary | null;
  /** 재생이 마지막 프레임에 닿으면 한 번 부른다 */
  onFinished?: () => void;
}

export function GamePanel({ grid, events, game, onFinished }: Props) {
  const frames = useMemo(() => buildFrames(grid, events ?? []), [grid, events]);
  const last = frames.length - 1;
  const [index, setIndex] = useState(0);
  // 결과가 오면 1배속 자동 재생(M3 정의서 4.5절)
  const [playing, setPlaying] = useState(events !== null);
  const [speed, setSpeed] = useState<(typeof SPEEDS)[number]>(1);
  const finishedRef = useRef(false);
  const running = playing && index < last;

  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => setIndex((i) => Math.min(i + 1, last)), FRAME_MS / speed);
    return () => clearInterval(timer);
  }, [running, speed, last]);

  useEffect(() => {
    if (events !== null && index === last && !finishedRef.current) {
      finishedRef.current = true;
      onFinished?.();
    }
  }, [events, index, last, onFinished]);

  const frame = frames[index];
  const atEnd = events !== null && index === last;
  const message =
    eventMessage(frame.event) ??
    (atEnd && game?.stop_reason === "max_actions" ? `행동 수 ${game.max_actions}을 넘었다` : null);
  const disabled = events === null;

  return (
    <section className="game-panel">
      <div className="game-stage">
        <GameCanvas
          frame={frame}
          prev={playing && index > 0 ? frames[index - 1] : null}
          durationMs={FRAME_MS / speed}
          shake={Boolean(frame.event?.bump)}
        />
        {message && (
          <p className={frame.event?.bump || game?.stop_reason ? "game-message fail" : "game-message"} role="status">
            {message}
          </p>
        )}
      </div>
      <div className="game-controls">
        <Button
          size="sm"
          icon="restart"
          onClick={() => {
            setIndex(0);
            setPlaying(true);
          }}
          disabled={disabled}
        >
          처음부터
        </Button>
        <Button
          size="sm"
          icon={running ? "pause" : "play"}
          onClick={() => setPlaying(!running)}
          disabled={disabled || index >= last}
        >
          {running ? "일시정지" : "재생"}
        </Button>
        <Button
          size="sm"
          icon="end"
          onClick={() => {
            setIndex(last);
            setPlaying(false);
          }}
          disabled={disabled}
        >
          끝으로
        </Button>
        <span className="speed" role="group" aria-label="재생 속도">
          {SPEEDS.map((s) => (
            <Button
              key={s}
              size="sm"
              aria-pressed={speed === s}
              className={speed === s ? "active" : undefined}
              onClick={() => setSpeed(s)}
            >
              {s}x
            </Button>
          ))}
        </span>
        <span className="frame-counter" aria-label="현재 이벤트">
          {index}/{last}
        </span>
      </div>
      <p className="muted game-actions">
        행동 {frame.actions} / {grid.max_actions}
      </p>
    </section>
  );
}
