import { useCallback, useState } from "react";
import { useNavigate } from "react-router";
import { api, errorMessage } from "../api/client";
import type { AnswerResult, StageDetail } from "../api/types";
import { Button } from "../components/Button";
import { Callout } from "../components/Callout";
import { CodeEditor } from "../components/CodeEditor";
import { HintPanel } from "../components/HintPanel";
import { InfoCard } from "../components/InfoCard";
import { Markdown } from "../components/Markdown";
import { ResultPanel } from "../components/ResultPanel";
import { StageHeader } from "../components/StageHeader";
import { SubmissionHistory } from "../components/SubmissionHistory";
import { PredictSuccessModal } from "../components/SuccessModal";
import { useSummary } from "../components/SummaryContext";
import type { Outcome } from "../lib/result";
import { nextStep } from "../lib/stage";

export const WRONG_MESSAGE = "아니다. 다시 골라 보라";
export const RIGHT_MESSAGE = "맞았다";
export const QUESTION = "이 코드를 실행하면 무엇이 출력될까?";
const NOTHING = "(출력 없음)";

/**
 * S09 예측 스테이지(M20, FR-LRN-01~03). 코드를 읽고 출력을 고른다.
 * 답하기 전에는 코드가 잠겨 있고, 맞힌 뒤에만 코드를 바꿔 실행해 볼 수 있다.
 */
export function PredictPlay({ stage }: { stage: StageDetail }) {
  const stageId = stage.id;
  const choices = stage.choices ?? [];
  const navigate = useNavigate();
  const { refresh } = useSummary();
  const [hints, setHints] = useState<string[]>(stage.hints_opened);
  const [bestStars, setBestStars] = useState(stage.progress.best_stars);
  const [selected, setSelected] = useState<number | null>(null);
  // 이 화면에서 틀린 선택지. 정답은 알려주지 않고 고른 답만 끈다
  const [wrong, setWrong] = useState<number[]>([]);
  const [result, setResult] = useState<AnswerResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showSuccess, setShowSuccess] = useState(false);
  const [answered, setAnswered] = useState(0);
  // 맞힌 뒤 "코드 바꿔 실행해 보기"(판정·저장 없음)
  const [exploring, setExploring] = useState(false);
  const [code, setCode] = useState(stage.starter_code);
  const [runOutcome, setRunOutcome] = useState<Outcome | null>(null);
  const [running, setRunning] = useState(false);

  const correct = result?.correct === true;
  const explain = correct ? result.explain : null;
  const output = correct ? result.output : null;

  const submitAnswer = useCallback(async () => {
    if (selected === null || busy || correct) return;
    setBusy(true);
    setError(null);
    try {
      const data = await api.answer(stageId, selected);
      setResult(data);
      setAnswered((n) => n + 1);
      setBestStars(data.progress.best_stars);
      if (data.correct) {
        refresh();
        setShowSuccess(true);
      } else {
        setWrong((items) => [...items, selected]);
        setSelected(null);
      }
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }, [busy, correct, refresh, selected, stageId]);

  const run = useCallback(async () => {
    if (!exploring || running) return;
    setRunning(true);
    setError(null);
    try {
      const data = await api.run(stageId, code);
      setRunOutcome((prev) => ({ kind: "run", attempt: (prev?.attempt ?? 0) + 1, result: data }));
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setRunning(false);
    }
  }, [code, exploring, running, stageId]);

  const openHint = useCallback(async () => {
    try {
      const data = await api.nextHint(stageId);
      setHints(data.hints_opened);
    } catch (e) {
      setError(errorMessage(e));
    }
  }, [stageId]);

  /** 다시 풀기: 선택을 비운다. 다시 답하면 첫 답이 아니다 */
  const retry = () => {
    setResult(null);
    setSelected(null);
    setWrong([]);
    setExploring(false);
    setRunOutcome(null);
    setCode(stage.starter_code);
  };

  const next = result ? result.next_stage_id : stage.next_stage_id;
  const nextNewChapter = result ? result.next_new_chapter : stage.next_new_chapter;
  const { label: nextLabel, path: nextPath } = nextStep(stage.area, next, nextNewChapter);

  return (
    <main className="stage-page">
      <StageHeader stage={stage} bestStars={bestStars} />
      <div className="stage-body">
        <aside className="stage-info">
          <InfoCard title="목표">
            <Markdown text={stage.goal} />
          </InfoCard>
          <InfoCard title="개념">
            <Markdown text={stage.concept} />
          </InfoCard>
          {explain && (
            <InfoCard title="설명">
              <Markdown text={explain} />
            </InfoCard>
          )}
          <InfoCard>
            <HintPanel opened={hints} total={stage.hints_total} onOpen={openHint} />
          </InfoCard>
          <InfoCard>
            <SubmissionHistory stageId={stageId} version={answered} />
          </InfoCard>
        </aside>
        <div className={exploring ? "stage-work" : "stage-work predicting"}>
          {exploring && (
            <div className="toolbar">
              <Button icon="play" kbd="Ctrl+Enter" onClick={() => void run()} disabled={running}>
                {running ? "실행 중" : "실행"}
              </Button>
              <Button icon="reset" onClick={() => setCode(stage.starter_code)}>
                처음 코드로
              </Button>
              {error && <span className="run-error">{error}</span>}
            </div>
          )}
          <CodeEditor
            value={code}
            onChange={setCode}
            onRun={() => void run()}
            onSubmit={() => {}}
            errorLine={null}
            errorKey={0}
            readOnly={!exploring}
          />
          {exploring ? (
            <ResultPanel key={runOutcome?.attempt ?? 0} outcome={runOutcome} runOnly />
          ) : (
            <section className="predict-panel" aria-label="답 고르기">
              <p className="predict-question">{QUESTION}</p>
              <ol className="choices">
                {choices.map((choice, i) => {
                  const tried = wrong.includes(i);
                  const isAnswer = correct && selected === i;
                  const state = isAnswer ? "correct" : tried ? "wrong" : selected === i ? "selected" : "";
                  return (
                    <li key={i}>
                      <Button
                        className={`choice ${state}`.trim()}
                        aria-pressed={selected === i}
                        disabled={tried || correct || busy}
                        onClick={() => setSelected(i)}
                      >
                        <span className="choice-no">{i + 1}</span>
                        <span className="choice-output mono">{choice.trimEnd() || NOTHING}</span>
                        {tried && <span className="choice-note">이미 고른 답</span>}
                      </Button>
                    </li>
                  );
                })}
              </ol>
              <div className="predict-actions">
                {!correct && (
                  <Button variant="primary" icon="check" onClick={() => void submitAnswer()} disabled={selected === null || busy}>
                    {busy ? "확인 중" : "답하기"}
                  </Button>
                )}
                {correct && (
                  <>
                    <Button icon="play" onClick={() => setExploring(true)}>
                      코드 바꿔 실행해 보기
                    </Button>
                    <Button icon="reset" onClick={retry}>
                      다시 풀기
                    </Button>
                  </>
                )}
                {error && !exploring && <span className="run-error">{error}</span>}
              </div>
              {result && !correct && (
                <Callout tone="danger" role="alert">
                  {WRONG_MESSAGE}
                </Callout>
              )}
              {correct && (
                <Callout tone="gold">
                  <strong>{RIGHT_MESSAGE}</strong> 실제 출력:
                  <pre className="output">{output?.trimEnd() || NOTHING}</pre>
                </Callout>
              )}
            </section>
          )}
        </div>
      </div>
      {showSuccess && result?.correct && (
        // 창의 "다시 하기"는 창만 닫는다. 설명과 실행해 보기를 볼 수 있게 결과는 남긴다
        <PredictSuccessModal
          result={result}
          nextLabel={nextLabel}
          onRetry={() => setShowSuccess(false)}
          onNext={() => navigate(nextPath)}
        />
      )}
    </main>
  );
}
