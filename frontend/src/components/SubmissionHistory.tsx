import { useState } from "react";
import { api } from "../api/client";
import { useApi } from "../lib/useApi";
import { PassBadge } from "./Badge";
import { Button } from "./Button";
import { CardTitle } from "./InfoCard";
import { Loading } from "./LoadState";
import { Stars } from "./Stars";

export const NO_SUBMISSIONS = "아직 제출하지 않았다";

/** 스테이지의 내 제출 기록(M5, FR-ACC-03). version이 바뀌면 다시 읽는다 */
export function SubmissionHistory({ stageId, version }: { stageId: string; version: number }) {
  const { data, error } = useApi(() => api.submissions(stageId), [stageId, version]);
  const records = data?.submissions ?? null;
  const [openId, setOpenId] = useState<number | null>(null);

  return (
    <div className="history">
      <CardTitle>제출 기록</CardTitle>
      {error && <p className="warn">{error}</p>}
      {!error && records === null && <Loading compact />}
      {records?.length === 0 && <p className="muted">{NO_SUBMISSIONS}</p>}
      {records && records.length > 0 && (
        <ul className="history-list">
          {records.map((r) => (
            <li key={r.id}>
              <div className="history-row">
                <PassBadge passed={r.passed} />
                {r.passed && <Stars count={r.stars} size={13} />}
                <time className="muted" dateTime={r.created_at}>
                  {formatTime(r.created_at)}
                </time>
                {r.choice !== null && r.choice !== undefined ? (
                  // 예측 스테이지는 코드 대신 고른 답 번호(M20)
                  <span className="history-choice">{choiceLabel(r.choice)}</span>
                ) : (
                  <Button
                    size="sm"
                    variant="ghost"
                    aria-expanded={openId === r.id}
                    onClick={() => setOpenId(openId === r.id ? null : r.id)}
                  >
                    {openId === r.id ? "코드 닫기" : "코드 보기"}
                  </Button>
                )}
              </div>
              {openId === r.id && <pre className="output history-code">{r.code}</pre>}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** 예측 답 번호(0부터)를 화면 번호(1부터)로 */
export function choiceLabel(choice: number): string {
  return `${choice + 1}번 선택`;
}

/** 서버 시각(UTC, 시간대 없음)을 이 브라우저 시간으로 짧게 쓴다 */
export function formatTime(value: string): string {
  const date = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(value) ? value : `${value}Z`);
  if (Number.isNaN(date.getTime())) return value;
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${date.getMonth() + 1}/${date.getDate()} ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}
