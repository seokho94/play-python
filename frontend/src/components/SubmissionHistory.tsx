import { useEffect, useState } from "react";
import { api, errorMessage } from "../api/client";
import type { SubmissionRecord } from "../api/types";
import { Button } from "./Button";
import { Stars } from "./Stars";

export const NO_SUBMISSIONS = "아직 제출하지 않았다";

/** 스테이지의 내 제출 기록(M5, FR-ACC-03). version이 바뀌면 다시 읽는다 */
export function SubmissionHistory({ stageId, version }: { stageId: string; version: number }) {
  const [records, setRecords] = useState<SubmissionRecord[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [openId, setOpenId] = useState<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .submissions(stageId)
      .then((data) => {
        if (cancelled) return;
        setRecords(data.submissions);
        setError(null);
      })
      .catch((e: unknown) => {
        if (!cancelled) setError(errorMessage(e));
      });
    return () => {
      cancelled = true;
    };
  }, [stageId, version]);

  return (
    <div className="history">
      <h3>제출 기록</h3>
      {error && <p className="warn">{error}</p>}
      {!error && records === null && <p className="muted">불러오는 중…</p>}
      {records?.length === 0 && <p className="muted">{NO_SUBMISSIONS}</p>}
      {records && records.length > 0 && (
        <ul className="history-list">
          {records.map((r) => (
            <li key={r.id}>
              <div className="history-row">
                <span className={r.passed ? "badge pass" : "badge fail"}>{r.passed ? "통과" : "실패"}</span>
                {r.passed && <Stars count={r.stars} size={13} />}
                <time className="muted" dateTime={r.created_at}>
                  {formatTime(r.created_at)}
                </time>
                <Button
                  size="sm"
                  variant="ghost"
                  aria-expanded={openId === r.id}
                  onClick={() => setOpenId(openId === r.id ? null : r.id)}
                >
                  {openId === r.id ? "코드 닫기" : "코드 보기"}
                </Button>
              </div>
              {openId === r.id && <pre className="output history-code">{r.code}</pre>}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** 서버 시각(UTC, 시간대 없음)을 이 브라우저 시간으로 짧게 쓴다 */
export function formatTime(value: string): string {
  const date = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(value) ? value : `${value}Z`);
  if (Number.isNaN(date.getTime())) return value;
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${date.getMonth() + 1}/${date.getDate()} ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}
