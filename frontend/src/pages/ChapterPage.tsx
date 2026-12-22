import { useEffect, useState } from "react";
import { Link } from "react-router";
import { api, errorMessage } from "../api/client";
import type { ChapterDetail, StageSummary } from "../api/types";
import { ErrorBox, Loading } from "../components/LoadState";
import { Markdown } from "../components/Markdown";
import { Stars } from "../components/Stars";

const STATE_LABEL = { locked: "잠김", open: "열림", cleared: "완료" } as const;
const TYPE_LABEL: Record<string, string> = { quiz: "문제 풀이형", grid: "캐릭터 조작형" };

/** 진입 시 선택: 첫 번째 열린 미완료 스테이지, 모두 완료면 첫 스테이지 */
function initialSelection(stages: StageSummary[]): string | null {
  return (stages.find((s) => s.state === "open") ?? stages[0])?.id ?? null;
}

/** S02 챕터 */
export function ChapterPage({ chapterId }: { chapterId: string }) {
  const [data, setData] = useState<ChapterDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .chapter(chapterId)
      .then((d) => {
        if (cancelled) return;
        setData(d);
        setSelected(initialSelection(d.stages));
      })
      .catch((e) => !cancelled && setError(errorMessage(e)));
    return () => {
      cancelled = true;
    };
  }, [chapterId]);

  if (error)
    return (
      <main className="page">
        <ErrorBox message={error} />
        <Link to="/">← 챕터 목록</Link>
      </main>
    );
  if (!data) return <Loading />;

  const stage = data.stages.find((s) => s.id === selected) ?? null;
  return (
    <main className="page">
      <div className="page-head">
        <Link to="/">← 챕터 목록</Link>
        <h1>
          {data.position}장 {data.title}
        </h1>
      </div>
      <Markdown text={data.intro} />
      <ol className="stage-path">
        {data.stages.map((s, i) => (
          <li key={s.id}>
            <button
              type="button"
              className={`stage-node ${s.state}${s.id === selected ? " selected" : ""}`}
              onClick={() => setSelected(s.id)}
              aria-pressed={s.id === selected}
            >
              <span className="stage-no">{i + 1}</span>
              <span className="stage-name">{s.title}</span>
              <span className="stage-state">
                {s.state === "cleared" ? <Stars count={s.best_stars} /> : STATE_LABEL[s.state]}
              </span>
            </button>
          </li>
        ))}
      </ol>
      {stage && (
        <section className="stage-summary">
          <h2>
            {data.stages.indexOf(stage) + 1}. {stage.title} · {TYPE_LABEL[stage.type] ?? stage.type}
          </h2>
          <Markdown text={stage.goal} />
          {stage.state === "locked" ? (
            <button type="button" className="primary" disabled>
              잠김
            </button>
          ) : (
            <Link className="button primary" to={`/stages/${stage.id}`}>
              시작 →
            </Link>
          )}
        </section>
      )}
    </main>
  );
}
