import { useState } from "react";
import type { CheckResult, Misconception, RunResult, SubmissionResult } from "../api/types";
import {
  caseCall,
  hasError,
  pickTab,
  showValue,
  sortChecks,
  type Outcome,
  type ResultTab,
} from "../lib/result";
import { Badge, FAIL_LABEL, PASS_LABEL, PassBadge } from "./Badge";
import { Button } from "./Button";
import { Callout } from "./Callout";
import { GameApiHelp } from "./GameApiHelp";
import { Markdown } from "./Markdown";

type Tab = ResultTab | "game-api";

const TABS: { id: Tab; label: string }[] = [
  { id: "output", label: "출력" },
  { id: "judge", label: "판정" },
  { id: "error", label: "에러" },
];

export const EMPTY_MESSAGE = "실행으로 결과를 확인하고, 제출로 판정을 받는다.";
export const RUN_ONLY_MESSAGE = "코드를 바꾸고 실행해 결과를 확인한다. 판정은 하지 않는다.";
export const RUN_JUDGE_MESSAGE = "실행은 판정하지 않는다. 제출하면 조건을 판정한다.";
export const MISCONCEPTION_TITLE = "짚어 볼 점";
export const CALL_HINT_MESSAGE = "함수는 만들기만 해서는 실행되지 않는다. 아래 줄을 코드 끝에 넣고 실행해 본다.";

interface Props {
  /** 마지막 동작(실행·제출)의 결과. 동작마다 key를 바꿔 다시 만든다. 처음 탭은 결과로 고른다 */
  outcome: Outcome | null;
  functionName?: (checkId: string) => string | undefined;
  /** 캐릭터 조작형: "게임 API" 탭을 보여준다 */
  showGameApi?: boolean;
  /** 캐릭터 조작형 재생 중: 결과를 아직 보여주지 않는다 */
  pending?: boolean;
  /** 함수 스테이지: 실행 출력이 비면 보여줄 호출 예시(M11) */
  callHint?: string | null;
  /** 판정이 없는 화면(M20 예측 스테이지 실행해 보기): 제출 안내를 빼고 실행 안내만 */
  runOnly?: boolean;
}

export function ResultPanel({
  outcome,
  functionName,
  showGameApi = false,
  pending = false,
  callHint = null,
  runOnly = false,
}: Props) {
  const [tab, setTab] = useState<Tab>(
    outcome ? pickTab(outcome.result, outcome.kind) : showGameApi ? "game-api" : "output",
  );
  // 판정이 없는 화면에는 판정 탭을 두지 않는다
  const baseTabs = runOnly ? TABS.filter((t) => t.id !== "judge") : TABS;
  const tabs = showGameApi ? [...baseTabs, { id: "game-api" as const, label: "게임 API" }] : baseTabs;
  const placeholder = pending ? "재생 중…" : runOnly ? RUN_ONLY_MESSAGE : EMPTY_MESSAGE;
  const result = outcome?.result ?? null;
  const ready = result !== null && !pending;

  if (!ready && !showGameApi) {
    return (
      <section className="result-panel">
        <p className="muted">{placeholder}</p>
      </section>
    );
  }

  return (
    <section className="result-panel">
      <div className="result-head">
        <div className="tabs" role="tablist">
          {tabs.map((t) => (
            <Button
              key={t.id}
              variant="ghost"
              role="tab"
              aria-selected={tab === t.id}
              className={tab === t.id ? "tab active" : "tab"}
              onClick={() => setTab(t.id)}
            >
              {t.label}
            </Button>
          ))}
        </div>
        {outcome && (
          <span className={`result-kind ${outcome.kind}`}>{outcome.kind === "run" ? "실행 결과" : "제출 결과"}</span>
        )}
      </div>
      <div className="tab-body" role="tabpanel">
        {tab === "game-api" && <GameApiHelp />}
        {tab !== "game-api" && !ready && <p className="muted">{placeholder}</p>}
        {tab !== "game-api" && ready && <MisconceptionNotes items={result.misconceptions ?? []} />}
        {tab === "output" && ready && (
          <OutputTab result={result} callHint={outcome?.kind === "run" ? callHint : null} />
        )}
        {tab === "judge" && ready && outcome?.kind === "submit" && (
          <JudgeTab result={outcome.result} functionName={functionName} />
        )}
        {tab === "judge" && ready && outcome?.kind === "run" && <p className="muted">{RUN_JUDGE_MESSAGE}</p>}
        {tab === "error" && ready && <ErrorDetail result={result} />}
      </div>
    </section>
  );
}

/** 오개념 설명(M23). 탭 본문 맨 위에 두어 어느 탭에서나 보이고 탭을 바꾸지 않는다 */
function MisconceptionNotes({ items }: { items: Misconception[] }) {
  if (items.length === 0) return null;
  return (
    <Callout tone="gold" className="misconceptions">
      <h4>{MISCONCEPTION_TITLE}</h4>
      <ul>
        {items.map((m) => (
          <li key={m.key}>
            <p className="misconception-title">
              <strong>{m.title}</strong>
              {m.line !== null && <span className="muted"> · {m.line}번째 줄</span>}
            </p>
            <Markdown text={m.explain} />
            <div className="hint">
              <Markdown text={`힌트: ${m.hint}`} />
            </div>
          </li>
        ))}
      </ul>
    </Callout>
  );
}

function OutputTab({ result, callHint }: { result: RunResult | SubmissionResult; callHint: string | null }) {
  const showHint = callHint !== null && !result.stdout && !hasError(result);
  return (
    <div>
      <pre className="output">{result.stdout || "(출력 없음)"}</pre>
      {showHint && (
        <Callout tone="gold" className="call-hint">
          <p>{CALL_HINT_MESSAGE}</p>
          <pre className="output">{callHint}</pre>
        </Callout>
      )}
      {result.stdout_truncated && <p className="warn">출력이 너무 길어 잘렸다</p>}
      {result.stderr && (
        <>
          <h4>표준 에러</h4>
          <pre className="output stderr">{result.stderr}</pre>
        </>
      )}
    </div>
  );
}

function JudgeTab({
  result,
  functionName,
}: {
  result: SubmissionResult;
  functionName?: (checkId: string) => string | undefined;
}) {
  return (
    <ul className="checks">
      {sortChecks(result.checks).map((check) => (
        <CheckRow key={check.id} check={check} name={functionName?.(check.id)} />
      ))}
    </ul>
  );
}

function CheckRow({ check, name }: { check: CheckResult; name?: string }) {
  return (
    <li className={check.passed ? "check pass" : "check fail"}>
      <PassBadge passed={check.passed} icon />
      {check.bonus && <Badge tone="bonus">보너스</Badge>}
      <span className="check-id">{check.id}</span>
      <span className="check-message">{check.message}</span>
      {check.cases && check.cases.length > 0 && (
        <table className="cases">
          <thead>
            <tr>
              <th>호출</th>
              <th>기대값</th>
              <th>실제값</th>
              <th>결과</th>
            </tr>
          </thead>
          <tbody>
            {check.cases.map((c) => (
              <tr key={c.index}>
                <td>
                  <code>{caseCall(name ?? "f", c)}</code>
                </td>
                <td>
                  <code>{showValue(c.expected_repr, c.expected)}</code>
                </td>
                <td>
                  <code>{c.error ?? showValue(c.actual_repr, c.actual)}</code>
                </td>
                <td>{c.passed ? PASS_LABEL : FAIL_LABEL}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </li>
  );
}

/** 에러 해설과 원문 에러. 결과 영역 에러 탭과 수업 예제(M21)가 같이 쓴다 */
export function ErrorDetail({ result }: { result: RunResult | SubmissionResult }) {
  const guide = result.error_guide;
  // 실행 상태 해설도 서버가 errors.yaml에서 붙인다(M19)
  if (!guide && !result.error) {
    return <p className="muted">에러가 없다.</p>;
  }
  return (
    <Callout tone="danger" className="error-guide">
      {guide && (
        <>
          <h4>{guide.title}</h4>
          <p>{guide.explain}</p>
          <p className="hint">힌트: {guide.hint}</p>
        </>
      )}
      {result.error && (
        <pre className="output stderr">
          {result.error.line !== null ? `${result.error.line}번째 줄: ` : ""}
          {result.error.type}: {result.error.message}
        </pre>
      )}
    </Callout>
  );
}
