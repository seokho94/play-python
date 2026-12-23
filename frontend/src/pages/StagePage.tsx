import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router";
import { api, errorMessage } from "../api/client";
import type { GameGoal, PublicCheck, StageDetail } from "../api/types";
import { BackLink } from "../components/BackLink";
import { BossBadge } from "../components/Badge";
import { Button } from "../components/Button";
import { CodeEditor } from "../components/CodeEditor";
import { ConfirmModal } from "../components/ConfirmModal";
import { GamePanel } from "../components/GamePanel";
import { HintPanel } from "../components/HintPanel";
import { Icon } from "../components/Icon";
import { InfoCard } from "../components/InfoCard";
import { Loading, PageError } from "../components/LoadState";
import { Markdown } from "../components/Markdown";
import { ResultPanel } from "../components/ResultPanel";
import { Stars } from "../components/Stars";
import { SubmissionHistory } from "../components/SubmissionHistory";
import { SuccessModal } from "../components/SuccessModal";
import { useSummary } from "../components/SummaryContext";
import { Toast } from "../components/Toast";
import { createDebouncer } from "../lib/debounce";
import { DUNGEON_HINT_MESSAGE, RECORD_LABEL, efficiencyText, hiddenMapsText, roomRecord } from "../lib/dungeon";
import { paths } from "../lib/paths";
import { callExample, caseCall, hasError, showValue, submitBlock, type Outcome } from "../lib/result";
import { useApi } from "../lib/useApi";

const DRAFT_DELAY_MS = 1000;
const SAVE_ERROR_MS = 3000;
export const SAVE_ERROR_MESSAGE = "작성 중인 코드를 저장하지 못했다";

/** S03 스테이지(문제 풀이형), S04 스테이지(캐릭터 조작형). 불러오기만 하고 플레이는 StagePlay가 맡는다 */
export function StagePage({ stageId }: { stageId: string }) {
  const { data, error, reload } = useApi(() => api.stage(stageId), [stageId]);
  if (error) return <PageError message={error} onRetry={reload} back={{ to: paths.home, label: "챕터 목록" }} />;
  if (!data) return <Loading />;
  return <StagePlay stage={data} />;
}

/** 불러온 스테이지 플레이 화면. 상태는 처음 받은 stage로 초기화한다 */
export function StagePlay({ stage }: { stage: StageDetail }) {
  const stageId = stage.id;
  const navigate = useNavigate();
  const { refresh } = useSummary();
  const [code, setCode] = useState(stage.draft_code ?? stage.starter_code);
  const [hints, setHints] = useState<string[]>(stage.hints_opened);
  const [bestStars, setBestStars] = useState(stage.progress.best_stars);
  // 마지막 동작(실행·제출)의 결과(M8)
  const [outcome, setOutcome] = useState<Outcome | null>(null);
  const [busy, setBusy] = useState<Outcome["kind"] | null>(null);
  const [runError, setRunError] = useState<string | null>(null);
  // 저장 실패 횟수: 알림을 key로 다시 띄워 표시 시간을 새로 센다. 0이면 알림 없음
  const [saveFailures, setSaveFailures] = useState(0);
  const [confirmReset, setConfirmReset] = useState(false);
  const [showSuccess, setShowSuccess] = useState(false);
  // 캐릭터 조작형 실행: 재생이 끝나야 출력을 보여준다. 게임 화면은 마지막 실행의 재생만 보여준다
  const [revealed, setRevealed] = useState(true);
  const [replay, setReplay] = useState<{ attempt: number; outcome: Outcome } | null>(null);
  const [attempt, setAttempt] = useState(0);
  // 제출 횟수: 제출 기록 카드를 다시 읽는다(M5)
  const [submitted, setSubmitted] = useState(0);
  // 제출은 지금 코드로 실행한 뒤에만 한다(M9)
  const [lastRunCode, setLastRunCode] = useState<string | null>(null);
  const blocked = submitBlock(lastRunCode, code);

  const noteSaveFailure = useCallback(() => setSaveFailures((n) => n + 1), []);
  const hideSaveError = useCallback(() => setSaveFailures(0), []);

  // 작성 중 코드: 마지막 입력 1초 뒤 저장(FR-PLY-09)
  const drafts = useMemo(
    () => createDebouncer<string>((value) => void api.saveDraft(stageId, value).catch(noteSaveFailure), DRAFT_DELAY_MS),
    [stageId, noteSaveFailure],
  );

  useEffect(() => {
    // 새로 고침·탭 닫기 때 대기 중인 저장을 바로 보낸다
    const onHide = () => {
      const pending = drafts.take();
      if (pending !== null) void api.saveDraft(stageId, pending, true).catch(() => {});
    };
    window.addEventListener("pagehide", onHide);
    return () => {
      window.removeEventListener("pagehide", onHide);
      drafts.flush();
    };
  }, [drafts, stageId]);

  const onChange = useCallback(
    (value: string) => {
      setCode(value);
      drafts.schedule(value);
    },
    [drafts],
  );

  /** 실행: 판정 없이 결과만. 제출: 판정·별·진행 기록(M8) */
  const execute = useCallback(
    async (kind: Outcome["kind"]) => {
      if (busy) return;
      if (kind === "submit" && blocked !== null) return;
      setBusy(kind);
      setRunError(null);
      // 실행·제출 모두 서버가 작성 중 코드를 저장한다
      drafts.cancel();
      try {
        const next = attempt + 1;
        const result = kind === "run" ? await api.run(stageId, code) : await api.submit(stageId, code);
        const nextOutcome = { kind, attempt: next, result } as Outcome;
        const isGrid = result.events !== null;
        setAttempt(next);
        setOutcome(nextOutcome);
        if (nextOutcome.kind === "run") {
          setLastRunCode(code);
          // 실행만 재생한다. 제출은 판정만 보여준다(M9)
          setReplay(isGrid ? { attempt: next, outcome: nextOutcome } : null);
          setRevealed(!isGrid);
        } else {
          setRevealed(true);
          setSubmitted((n) => n + 1);
          setBestStars(nextOutcome.result.progress.best_stars);
          if (nextOutcome.result.passed) {
            refresh();
            setShowSuccess(true);
          }
        }
      } catch (e) {
        setRunError(errorMessage(e));
      } finally {
        setBusy(null);
      }
    },
    [attempt, blocked, busy, code, drafts, refresh, stageId],
  );

  const openHint = useCallback(async () => {
    try {
      const data = await api.nextHint(stageId);
      setHints(data.hints_opened);
    } catch (e) {
      setRunError(errorMessage(e));
    }
  }, [stageId]);

  const onReplayFinished = useCallback(() => setRevealed(true), []);

  const reset = () => {
    setConfirmReset(false);
    setReplay(null);
    setRevealed(true);
    setCode(stage.starter_code);
    drafts.cancel();
    api.saveDraft(stageId, stage.starter_code).catch(noteSaveFailure);
  };

  const functionNames = useMemo(() => {
    const names = new Map<string, string>();
    for (const c of stage.checks) if (c.name) names.set(c.id, c.name);
    return names;
  }, [stage]);
  const callHint = useMemo(() => callExample(stage.checks), [stage]);

  const dungeon = stage.area === "dungeon";
  // 제출 뒤에는 결과를 반영한 서버 값을 쓴다(던전 보스가 이번 제출로 열릴 수 있다)
  const submittedResult = outcome?.kind === "submit" ? outcome.result : null;
  const next = submittedResult ? submittedResult.next_stage_id : stage.next_stage_id;
  const nextNewChapter = submittedResult ? submittedResult.next_new_chapter : stage.next_new_chapter;
  const nextLabel = dungeon
    ? next
      ? "다음 방 →"
      : "던전 지도로"
    : !next
      ? "처음으로"
      : nextNewChapter
        ? "다음 챕터 →"
        : "다음 스테이지 →";
  const nextPath = next ? paths.stage(next) : dungeon ? paths.dungeon : paths.home;
  const floorPath = paths.floor(stage.chapter_id);
  const current = outcome?.result ?? null;
  const errorLine = current && hasError(current) ? (current.error?.line ?? null) : null;
  const record = roomRecord(false, bestStars);
  const efficiency = efficiencyText(stage.efficiency, stage.time_limit_sec);

  return (
    <main className="stage-page">
      <div className="stage-head">
        {dungeon ? (
          <BackLink to={floorPath}>
            던전 {stage.chapter_position}층 {stage.chapter_title}
          </BackLink>
        ) : (
          <BackLink to={paths.chapter(stage.chapter_id)}>
            {stage.chapter_position}장 {stage.chapter_title}
          </BackLink>
        )}
        <h1>
          {dungeon ? stage.title : `${stage.chapter_position}-${stage.stage_position} ${stage.title}`}
          {stage.is_boss && <BossBadge />}
        </h1>
        {dungeon ? (
          <span className="best">
            기록 <span className={`record ${record}`}>{RECORD_LABEL[record]}</span>
          </span>
        ) : (
          <span className="best">
            최고 <Stars count={bestStars} />
          </span>
        )}
      </div>
      <div className="stage-body">
        <aside className="stage-info">
          <InfoCard title="목표">
            <Markdown text={stage.goal} />
            <ChecksInfo checks={stage.checks} />
            {stage.hidden_maps > 0 && (
              <p className="stage-notice">
                <Icon name="lock" size={14} /> {hiddenMapsText(stage.hidden_maps)}
              </p>
            )}
            {efficiency && (
              <p className="stage-notice">
                <Icon name="lock" size={14} /> {efficiency}
              </p>
            )}
          </InfoCard>
          {stage.grid && (
            <InfoCard>
              <GamePanel
                key={replay ? replay.attempt : "initial"}
                grid={stage.grid}
                events={replay ? replay.outcome.result.events : null}
                game={replay ? replay.outcome.result.game : null}
                onFinished={onReplayFinished}
              />
            </InfoCard>
          )}
          <InfoCard title="개념">
            <Markdown text={stage.concept} />
          </InfoCard>
          <InfoCard>
            <HintPanel
              opened={hints}
              total={stage.hints_total}
              onOpen={openHint}
              confirmMessage={dungeon ? DUNGEON_HINT_MESSAGE : undefined}
            />
          </InfoCard>
          <InfoCard>
            <SubmissionHistory stageId={stageId} version={submitted} />
          </InfoCard>
        </aside>
        <div className="stage-work">
          <div className="toolbar">
            <Button icon="play" kbd="Ctrl+Enter" onClick={() => void execute("run")} disabled={busy !== null}>
              {busy === "run" ? "실행 중" : "실행"}
            </Button>
            <Button
              variant="primary"
              icon="check"
              kbd="Ctrl+Shift+Enter"
              onClick={() => void execute("submit")}
              disabled={busy !== null || blocked !== null}
              aria-describedby={blocked ? "submit-block" : undefined}
            >
              {busy === "submit" ? "제출 중" : "제출"}
            </Button>
            <Button icon="reset" onClick={() => setConfirmReset(true)}>
              처음 코드로
            </Button>
            {blocked && busy === null && (
              <span id="submit-block" className="submit-block">
                {blocked}
              </span>
            )}
            {runError && <span className="run-error">{runError}</span>}
          </div>
          <CodeEditor
            value={code}
            onChange={onChange}
            onRun={() => void execute("run")}
            onSubmit={() => void execute("submit")}
            errorLine={errorLine}
            errorKey={attempt}
          />
          <ResultPanel
            key={attempt}
            outcome={outcome}
            functionName={(id) => functionNames.get(id)}
            showGameApi={stage.type === "grid"}
            pending={!revealed}
            callHint={callHint}
          />
        </div>
      </div>
      {confirmReset && (
        <ConfirmModal
          message="작성한 코드를 지우고 시작 코드로 되돌린다."
          confirmLabel="되돌리기"
          onConfirm={reset}
          onCancel={() => setConfirmReset(false)}
        />
      )}
      {saveFailures > 0 && (
        <Toast key={saveFailures} message={SAVE_ERROR_MESSAGE} durationMs={SAVE_ERROR_MS} onClose={hideSaveError} />
      )}
      {showSuccess && outcome?.kind === "submit" && (
        <SuccessModal
          result={outcome.result}
          nextLabel={nextLabel}
          onRetry={() => setShowSuccess(false)}
          onNext={() => navigate(nextPath)}
          onFloor={dungeon ? () => navigate(floorPath) : undefined}
        />
      )}
    </main>
  );
}

const GOAL_LABEL: Record<GameGoal, string> = {
  reach_exit: "출구에 도착",
  collect_all: "동전을 모두 줍기",
  defeat_all: "몬스터를 모두 물리치기",
};

function ChecksInfo({ checks }: { checks: PublicCheck[] }) {
  return (
    <>
      {checks.map((check) => (
        <div key={check.id} className="check-info">
          {check.kind === "output" && check.expected !== undefined && (
            <>
              <h4>기대 출력{check.bonus && " (보너스)"}</h4>
              <pre className="output">{check.expected}</pre>
            </>
          )}
          {check.kind === "function" && (
            <>
              <h4>
                함수 <code>{check.name}</code> 테스트{check.bonus && " (보너스)"}
              </h4>
              <ul>
                {check.cases?.map((c, i) => (
                  <li key={i}>
                    <code>{caseCall(check.name ?? "f", c)}</code> →{" "}
                    <code>{showValue(c.expected_repr, c.expected)}</code>
                  </li>
                ))}
              </ul>
              {(check.hidden_count ?? 0) > 0 && <p className="muted">숨은 테스트 {check.hidden_count}개</p>}
            </>
          )}
          {check.kind === "variable" && (
            <p>
              변수 <code>{check.name}</code>의 값을 확인한다{check.bonus && " (보너스)"}
            </p>
          )}
          {check.kind === "game" && check.goal && (
            <p className={check.bonus ? "goal bonus" : "goal"}>
              <Icon name={check.bonus ? "hint" : "check"} size={14} />
              {check.bonus ? "보너스" : "목표"}: {GOAL_LABEL[check.goal]}
            </p>
          )}
          {check.kind === "code" && (
            <p className="muted">
              {check.bonus ? "보너스 조건" : "코드 조건"}:{" "}
              {[
                check.require?.length ? `필수 ${check.require.join(", ")}` : null,
                check.forbid?.length ? `금지 ${check.forbid.join(", ")}` : null,
                check.max_lines ? `${check.max_lines}줄 이내` : null,
              ]
                .filter(Boolean)
                .join(" / ")}
            </p>
          )}
        </div>
      ))}
    </>
  );
}
