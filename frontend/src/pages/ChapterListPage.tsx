import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { api, errorMessage } from "../api/client";
import type { ChaptersResponse } from "../api/types";
import { Icon } from "../components/Icon";
import { ErrorBox, Loading } from "../components/LoadState";
import { Stars } from "../components/Stars";
import { Button, ButtonLink } from "../components/Button";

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
      <div className="page-title">
        <h1>마법 학교 시간표</h1>
        <p>주문(코드)을 써서 스테이지를 풀고 별을 모은다.</p>
      </div>
      {data.continue_stage_id && (
        <section className="card continue-card">
          <div>
            <div className="label">다음 스테이지</div>
            <div className="title">{data.continue_stage_title}</div>
          </div>
          <Button variant="primary" size="lg" onClick={() => navigate(`/stages/${data.continue_stage_id}`)}>
            이어서 하기: {data.continue_stage_title} →
          </Button>
        </section>
      )}
      <div className="chapter-grid">
        {data.chapters.map((chapter, i) => {
          const percent = chapter.stage_count ? (chapter.cleared_count / chapter.stage_count) * 100 : 0;
          const body = (
            <>
              <div className="chapter-no">
                <span>{i + 1}장</span>
                {chapter.locked && (
                  <span className="badge locked">
                    <Icon name="lock" size={12} /> 잠김
                  </span>
                )}
              </div>
              <div className="chapter-title">{chapter.title}</div>
              <div className="progress" aria-hidden="true">
                <span style={{ width: `${percent}%` }} />
              </div>
              <div className="chapter-meta">
                <span>
                  {chapter.cleared_count}/{chapter.stage_count} 완료
                </span>
                <span>
                  <Stars count={1} max={1} size={13} /> {chapter.stars}/{chapter.max_stars}
                </span>
              </div>
            </>
          );
          return chapter.locked ? (
            <div key={chapter.id} className="card chapter-card locked" aria-disabled="true">
              {body}
            </div>
          ) : (
            <Link key={chapter.id} className="card chapter-card" to={`/chapters/${chapter.id}`}>
              {body}
            </Link>
          );
        })}
      </div>
      {data.dungeon && data.dungeon.rooms_total > 0 && (
        <section className="card dungeon-card">
          <div>
            <div className="label">학교 밖</div>
            <div className="title">던전</div>
            <p className="muted">배운 것을 섞어 쓰는 어려운 방. 어느 층이든 바로 들어간다.</p>
            <p className="dungeon-record">
              방 {data.dungeon.rooms_cleared}/{data.dungeon.rooms_total} · 보스 {data.dungeon.bosses_defeated}/
              {data.dungeon.bosses_total}
            </p>
          </div>
          <ButtonLink size="lg" iconEnd="arrow" to="/dungeon">
            던전으로
          </ButtonLink>
        </section>
      )}
    </main>
  );
}
