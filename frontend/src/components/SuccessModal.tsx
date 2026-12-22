import { useEffect } from "react";
import type { SubmissionResult } from "../api/types";
import { starConditions } from "../lib/result";
import { Icon } from "./Icon";
import { Stars } from "./Stars";

interface Props {
  result: SubmissionResult;
  nextLabel: string;
  onNext: () => void;
  onRetry: () => void;
}

export function SuccessModal({ result, nextLabel, onNext, onRetry }: Props) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onRetry();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onRetry]);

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
          <button type="button" onClick={onRetry}>
            다시 하기
          </button>
          <button type="button" className="primary" onClick={onNext}>
            {nextLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
