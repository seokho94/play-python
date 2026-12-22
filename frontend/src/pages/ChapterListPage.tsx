import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { api, errorMessage } from "../api/client";
import type { ChaptersResponse } from "../api/types";
import { ErrorBox, Loading } from "../components/LoadState";

/** S01 챕터 목록 */
export function ChapterListPage() {
  const [data, setData] = useState<ChaptersResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const navigate = useNavigate();

  useEffect(() => {
    let cancelled = false;
    api
      .chapters()
      .then((d) => !cancelled && setData(d))
      .catch((e) => !cancelled && setError(errorMessage(e)));
    return () => {
      cancelled = true;
    };
  }, [attempt]);

  if (error)
    return (
      <ErrorBox
        message={error}
        onRetry={() => {
          setError(null);
          setAttempt((a) => a + 1);
        }}
      />
    );
  if (!data) return <Loading />;

  return (
    <main className="page">
      {data.continue_stage_id && (
        <button
          type="button"
          className="primary continue"
          onClick={() => navigate(`/stages/${data.continue_stage_id}`)}
        >
          이어서 하기: {data.continue_stage_title} →
        </button>
      )}
      <div className="chapter-grid">
        {data.chapters.map((chapter, i) => {
          const body = (
            <>
              <div className="chapter-no">
                {i + 1}장 {chapter.locked && <span className="badge locked">잠김</span>}
              </div>
              <div className="chapter-title">{chapter.title}</div>
              <div className="chapter-meta">
                {chapter.cleared_count}/{chapter.stage_count} · ★{chapter.stars}/{chapter.max_stars}
              </div>
            </>
          );
          return chapter.locked ? (
            <div key={chapter.id} className="chapter-card locked" aria-disabled="true">
              {body}
            </div>
          ) : (
            <Link key={chapter.id} className="chapter-card" to={`/chapters/${chapter.id}`}>
              {body}
            </Link>
          );
        })}
      </div>
    </main>
  );
}
