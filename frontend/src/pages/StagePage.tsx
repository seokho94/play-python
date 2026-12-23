import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router";
import { api, errorMessage } from "../api/client";
import type { GameGoal, PublicCheck, StageDetail } from "../api/types";
import { CodeEditor } from "../components/CodeEditor";
import { Button } from "../components/Button";
import { ConfirmModal } from "../components/ConfirmModal";
import { GamePanel } from "../components/GamePanel";
import { HintPanel } from "../components/HintPanel";
import { Icon } from "../components/Icon";
import { ErrorBox, Loading } from "../components/LoadState";
import { Markdown } from "../components/Markdown";
import { ResultPanel } from "../components/ResultPanel";
import { Stars } from "../components/Stars";
import { SuccessModal } from "../components/SuccessModal";
import { SubmissionHistory } from "../components/SubmissionHistory";
import { DUNGEON_HINT_MESSAGE, RECORD_LABEL, efficiencyText, hiddenMapsText, roomRecord } from "../lib/dungeon";
import { useSummary } from "../components/SummaryContext";
import { Toast } from "../components/Toast";
import { createDebouncer } from "../lib/debounce";
import { callExample, caseCall, hasError, showValue, submitBlock, type Outcome } from "../lib/result";

const DRAFT_DELAY_MS = 1000;
const SAVE_ERROR_MS = 3000;

/** S03 스테이지(문제 풀이형), S04 스테이지(캐릭터 조작형) */
export function StagePage({ stageId }: { stageId: string }) {
  const navigate = useNavigate();
  const { refresh } = useSummary();
  const [stage, setStage] = useState<StageDetail | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [hints, setHints] = useState<string[]>([]);
  const [bestStars, setBestStars] = useState(0);
  // 마지막 동작(실행·제출)의 결과(M8)
  const [outcome, setOutcome] = useState<Outcome | null>(null);
  const [busy, setBusy] = useState<Outcome["kind"] | null>(null);
  const [runError, setRunError] = useState<string | null>(null);
  const [saveFailed, setSaveFailed] = useState(false);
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

  useEffect(() => {
    let cancelled = false;
    api
      .stage(stageId)
      .then((d) => {
        if (cancelled) return;
        setStage(d);
        setCode(d.draft_code ?? d.starter_code);
        setHints(d.hints_opened);
        setBestStars(d.progress.best_stars);
      })
      .catch((e) => !cancelled && setLoadError(errorMessage(e)));
    return () => {
      cancelled = true;
    };
  }, [stageId]);

  // 작성 중 코드: 마지막 입력 1초 뒤 저장(FR-PLY-09)
  const drafts = useMemo(
    () =>
      createDebouncer<string>((value) => {
        api.saveDraft(stageId, value).catch(() => {
          setSaveFailed(true);
          setTimeout(() => setSaveFailed(false), SAVE_ERROR_MS);
        });
      }, DRAFT_DELAY_MS),
    [stageId],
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
    if (!stage) return;
    setConfirmReset(false);
    setReplay(null);
    setRevealed(true);
    setCode(stage.starter_code);
    drafts.cancel();
    api.saveDraft(stageId, stage.starter_code).catch(() => setSaveFailed(true));
  };

  const functionNames = useMemo(() => {
    const names = new Map<string, string>();
    for (const c of stage?.checks ?? []) if (c.name) names.set(c.id, c.name);
    return names;
  }, [stage]);
  const callHint = useMemo(() => callExample(stage?.checks ?? []), [stage]);

  if (loadError)
    return (
      <main className="page">
        <ErrorBox message={loadError} />
        <Link to="/" className="back-link">
          <Icon name="back" size={14} /> 챕터 목록
        </Link>
      </main>
    );
  if (!stage) return <Loading />;

  const dungeon = stage.area === "dungeon";
  // 제출 뒤에는 결과를 반영한 서버 값을 쓴다(던전 보스가 이번 제출로 열릴 수 있다)
  const next = outcome?.kind === "submit" ? outcome.result.next_stage_id : stage.next_stage_id;
  const nextLabel = dungeon
    ? next
      ? "다음 방 →"
      : "던전 지도로"
    : !next
      ? "처음으로"
      : next.split("-")[0] !== stage.chapter_id
        ? "다음 챕터 →"
        : "다음 스테이지 →";
  const nextPath = next ? `/stages/${next}` : dungeon ? "/dungeon" : "/";
  const floorPath = `/dungeon/${stage.chapter_id}`;
  const current = outcome?.result ?? null;
  const errorLine = current && hasError(current) ? (current.error?.line ?? null) : null;

  return (
    <main className="stage-page">
      <div className="stage-head">
        {dungeon ? (
          <Link to={floorPath} className="back-link">
            <Icon name="back" size={14} /> 던전 {stage.chapter_position}층 {stage.chapter_title}
          </Link>
        ) : (
          <Link to={`/chapters/${stage.chapter_id}`} className="back-link">
            <Icon name="back" size={14} /> {stage.chapter_position}장 {stage.chapter_title}
          </Link>
        )}
        <h1>{dungeon ? stage.title : `${stage.chapter_position}-${stage.stage_position} ${stage.title}`}</h1>
        {dungeon ? (
          <span className="best">
            기록 <span className={`record ${roomRecord(false, bestStars)}`}>{RECORD_LABEL[roomRecord(false, bestStars)]}</span>
          </span>
        ) : (
          <span className="best">
            최고 <Stars count={bestStars} />
          </span>
        )}
      </div>
      <div className="stage-body">
        <aside className="stage-info">
          <section className="card info-card">
            <h3>목표</h3>
            <Markdown text={stage.goal} />
            <ChecksInfo checks={stage.checks} />
            {stage.hidden_maps > 0 && (
              <p className="hidden-maps">
                <Icon name="lock" size={14} /> {hiddenMapsText(stage.hidden_maps)}
              </p>
            )}
            {stage.efficiency && (
              <p className="hidden-maps">
                <Icon name="lock" size={14} /> {efficiencyText(stage.efficiency, stage.time_limit_sec)}
              </p>
            )}
          </section>
          {stage.grid && (
            <section className="card info-card game-card">
            <GamePanel
              key={replay ? replay.attempt : "initial"}
              grid={stage.grid}
              events={replay ? replay.outcome.result.events : null}
              game={replay ? replay.outcome.result.game : null}
              onFinished={onReplayFinished}
            />
            </section>
          )}
          <section className="card info-card">
            <h3>개념</h3>
            <Markdown text={stage.concept} />
          </section>
          <section className="card info-card">
            <HintPanel
              opened={hints}
              total={stage.hints_total}
              onOpen={openHint}
              confirmMessage={dungeon ? DUNGEON_HINT_MESSAGE : undefined}
            />
          </section>
          <section className="card info-card">
            <SubmissionHistory stageId={stageId} version={submitted} />
          </section>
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
      {saveFailed && <Toast message="작성 중인 코드를 저장하지 못했다" />}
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
