import { useState } from "react";
import type { CheckResult, SubmissionResult } from "../api/types";
import { formatCall, formatValue, pickTab, sortChecks, statusMessage, type ResultTab } from "../lib/result";
import { GameApiHelp } from "./GameApiHelp";
import { Icon } from "./Icon";

type Tab = ResultTab | "game-api";

const TABS: { id: Tab; label: string }[] = [
  { id: "output", label: "출력" },
  { id: "judge", label: "판정" },
  { id: "error", label: "에러" },
];

interface Props {
  /** 새 결과마다 key를 바꿔 다시 만든다. 처음 탭은 결과 상태로 고른다. */
  result: SubmissionResult | null;
  functionName?: (checkId: string) => string | undefined;
  /** 캐릭터 조작형: "게임 API" 탭을 보여준다 */
  showGameApi?: boolean;
  /** 캐릭터 조작형 재생 중: 판정 결과를 아직 보여주지 않는다 */
  pending?: boolean;
}

export function ResultPanel({ result, functionName, showGameApi = false, pending = false }: Props) {
  const [tab, setTab] = useState<Tab>(result ? pickTab(result) : showGameApi ? "game-api" : "judge");
  const tabs = showGameApi ? [...TABS, { id: "game-api" as const, label: "게임 API" }] : TABS;
  const placeholder = pending ? "재생 중…" : "코드를 작성하고 실행하라.";

  if ((!result || pending) && !showGameApi) {
    return (
      <section className="result-panel">
        <p className="muted">{placeholder}</p>
      </section>
    );
  }

  return (
    <section className="result-panel">
      <div className="tabs" role="tablist">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            className={tab === t.id ? "tab active" : "tab"}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>
      <div className="tab-body" role="tabpanel">
        {tab === "game-api" && <GameApiHelp />}
        {tab !== "game-api" && (!result || pending) && <p className="muted">{placeholder}</p>}
        {tab === "output" && result && !pending && <OutputTab result={result} />}
        {tab === "judge" && result && !pending && <JudgeTab result={result} functionName={functionName} />}
        {tab === "error" && result && !pending && <ErrorTab result={result} />}
      </div>
    </section>
  );
}

function OutputTab({ result }: { result: SubmissionResult }) {
  return (
    <div>
      <pre className="output">{result.stdout || "(출력 없음)"}</pre>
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
      <span className={check.passed ? "badge pass" : "badge fail"}>
        <Icon name={check.passed ? "check" : "x"} size={12} />
        {check.passed ? "통과" : "실패"}
      </span>
      {check.bonus && <span className="badge bonus">보너스</span>}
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
                  <code>{formatCall(name ?? "f", c.args, c.kwargs)}</code>
                </td>
                <td>
                  <code>{formatValue(c.expected)}</code>
                </td>
                <td>
                  <code>{c.error ?? formatValue(c.actual)}</code>
                </td>
                <td>{c.passed ? "통과" : "실패"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </li>
  );
}

function ErrorTab({ result }: { result: SubmissionResult }) {
  const guide = result.error_guide;
  const status = statusMessage(result);
  if (!guide && !result.error && !status) {
    return <p className="muted">에러가 없다.</p>;
  }
  return (
    <div className="error-guide">
      {guide && (
        <>
          <h4>{guide.title}</h4>
          <p>{guide.explain}</p>
          <p className="hint">힌트: {guide.hint}</p>
        </>
      )}
      {status && !guide && <p>{status}</p>}
      {result.error && (
        <pre className="output stderr">
          {result.error.line !== null ? `${result.error.line}번째 줄: ` : ""}
          {result.error.type}: {result.error.message}
        </pre>
      )}
    </div>
  );
}
