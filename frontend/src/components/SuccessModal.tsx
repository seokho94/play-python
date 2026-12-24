import type { AnswerResult, SubmissionResult } from "../api/types";
import { dungeonConditions, dungeonGrade, dungeonTitle, floorLine } from "../lib/dungeon";
import { predictConditions, starConditions } from "../lib/result";
import { Button } from "./Button";
import { ConditionList } from "./ConditionList";
import { Modal, ModalActions } from "./Modal";
import { Stars } from "./Stars";

interface Props {
  result: SubmissionResult;
  nextLabel: string;
  onNext: () => void;
  onRetry: () => void;
  /** 던전 방(M15): 왼쪽 버튼이 "층 지도로"가 된다 */
  onFloor?: () => void;
}

export function SuccessModal({ result, nextLabel, onNext, onRetry, onFloor }: Props) {
  if (result.area === "dungeon") {
    return (
      <DungeonSuccess result={result} nextLabel={nextLabel} onNext={onNext} onFloor={onFloor ?? onRetry} onEscape={onRetry} />
    );
  }

  const best = result.progress.best_stars;
  return (
    <Modal label="스테이지 완료" className="success" onEscape={onRetry}>
      <h2>스테이지 완료</h2>
      <p className="big-stars">
        <Stars count={result.stars} size={40} animate />
      </p>
      {best !== result.stars && <p className="muted best-note">최고 별점 ★{best}</p>}
      <ConditionList items={starConditions(result)} />
      <ModalActions>
        <Button onClick={onRetry}>다시 하기</Button>
        <Button variant="primary" onClick={onNext} data-autofocus>
          {nextLabel}
        </Button>
      </ModalActions>
    </Modal>
  );
}

/** 던전 방 성공 창(M15 정의서 6절): 별 대신 기록 이름, 층 기록 한 줄 */
function DungeonSuccess({
  result,
  nextLabel,
  onNext,
  onFloor,
  onEscape,
}: {
  result: SubmissionResult;
  nextLabel: string;
  onNext: () => void;
  onFloor: () => void;
  onEscape: () => void;
}) {
  const title = dungeonTitle(result);
  return (
    <Modal label={title} className="success dungeon" onEscape={onEscape}>
      <h2>{title}</h2>
      {result.is_boss && <p className="dungeon-grade">{dungeonGrade(result.stars)}</p>}
      <ConditionList items={dungeonConditions(result)} />
      {result.floor && <p className="floor-line">{floorLine(result.floor)}</p>}
      <ModalActions>
        <Button onClick={onFloor}>층 지도로</Button>
        <Button variant="primary" onClick={onNext} data-autofocus>
          {nextLabel}
        </Button>
      </ModalActions>
    </Modal>
  );
}

/** 예측 스테이지 성공 창(M20). 별 조건은 맞힘, 힌트 없이, 첫 답에 맞힘 */
export function PredictSuccessModal({
  result,
  nextLabel,
  onNext,
  onRetry,
}: {
  result: AnswerResult;
  nextLabel: string;
  onNext: () => void;
  onRetry: () => void;
}) {
  const best = result.progress.best_stars;
  return (
    <Modal label="스테이지 완료" className="success" onEscape={onRetry}>
      <h2>스테이지 완료</h2>
      <p className="big-stars">
        <Stars count={result.stars} size={40} animate />
      </p>
      {best !== result.stars && <p className="muted best-note">최고 별점 ★{best}</p>}
      <ConditionList items={predictConditions(result)} />
      <ModalActions>
        <Button onClick={onRetry}>다시 하기</Button>
        <Button variant="primary" onClick={onNext} data-autofocus>
          {nextLabel}
        </Button>
      </ModalActions>
    </Modal>
  );
}
