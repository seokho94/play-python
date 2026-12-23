import { useEffect } from "react";
import type { SubmissionResult } from "../api/types";
import { dungeonConditions, dungeonTitle, floorLine } from "../lib/dungeon";
import { starConditions } from "../lib/result";
import { Icon } from "./Icon";
import { Stars } from "./Stars";
import { Button } from "./Button";

interface Props {
  result: SubmissionResult;
  nextLabel: string;
  onNext: () => void;
  onRetry: () => void;
  /** 던전 방(M15): 왼쪽 버튼이 "층 지도로"가 된다 */
  onFloor?: () => void;
}

export function SuccessModal({ result, nextLabel, onNext, onRetry, onFloor }: Props) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onRetry();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onRetry]);

  if (result.area === "dungeon") {
    return <DungeonSuccess result={result} nextLabel={nextLabel} onNext={onNext} onFloor={onFloor ?? onRetry} />;
  }

  const best = result.progress.best_stars;
  return (
    <div className="modal-backdrop">
      <div className="modal success" role="dialog" aria-modal="true" aria-label="스테이지 완료">
        <h2>스테이지 완료</h2>
        <p className="big-stars">
          <Stars count={result.stars} size={40} animate />
        </p>
        {best !== result.stars && <p className="muted best-note">최고 별점 ★{best}</p>}
        <ul className="star-conditions">
          {starConditions(result).map((c) => (
            <li key={c.label} className={c.ok ? "pass" : "fail"}>
              <Icon name={c.ok ? "check" : "x"} /> {c.label}
            </li>
          ))}
        </ul>
        <div className="modal-actions">
          <Button onClick={onRetry}>다시 하기</Button>
          <Button variant="primary" onClick={onNext}>
            {nextLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}

/** 던전 방 성공 창(M15 정의서 6절): 별 대신 기록 이름, 층 기록 한 줄 */
function DungeonSuccess({
  result,
  nextLabel,
  onNext,
  onFloor,
}: {
  result: SubmissionResult;
  nextLabel: string;
  onNext: () => void;
  onFloor: () => void;
}) {
  const title = dungeonTitle(result);
  return (
    <div className="modal-backdrop">
      <div className="modal success dungeon" role="dialog" aria-modal="true" aria-label={title}>
        <h2>{title}</h2>
        {result.is_boss && <p className="dungeon-grade">{result.stars >= 3 ? "완벽 클리어" : "클리어"}</p>}
        <ul className="star-conditions">
          {dungeonConditions(result).map((c) => (
            <li key={c.label} className={c.ok ? "pass" : "fail"}>
              <Icon name={c.ok ? "check" : "x"} /> {c.label}
            </li>
          ))}
        </ul>
        {result.floor && <p className="floor-line">{floorLine(result.floor)}</p>}
        <div className="modal-actions">
          <Button onClick={onFloor}>층 지도로</Button>
          <Button variant="primary" onClick={onNext}>
            {nextLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}
