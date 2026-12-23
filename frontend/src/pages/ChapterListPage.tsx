import { useNavigate } from "react-router";
import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { Button, ButtonLink } from "../components/Button";
import { Icon } from "../components/Icon";
import { Loading, PageError } from "../components/LoadState";
import { ProgressCard } from "../components/ProgressCard";
import { paths } from "../lib/paths";
import { useApi } from "../lib/useApi";

/** S01 챕터 목록 */
export function ChapterListPage() {
  const { data, error, reload } = useApi(() => api.chapters(), []);
  const navigate = useNavigate();

  if (error) return <PageError message={error} onRetry={reload} />;
  if (!data) return <Loading />;

  const continueId = data.continue_stage_id;
  return (
    <main className="page">
      <div className="page-title">
        <h1>마법 학교 시간표</h1>
        <p>주문(코드)을 써서 스테이지를 풀고 별을 모은다.</p>
      </div>
      {continueId && (
        <section className="card continue-card">
          <div>
            <div className="label">다음 스테이지</div>
            <div className="title">{data.continue_stage_title}</div>
          </div>
          <Button variant="primary" size="lg" onClick={() => navigate(paths.stage(continueId))}>
            이어서 하기: {data.continue_stage_title} →
          </Button>
        </section>
      )}
      <div className="chapter-grid">
        {data.chapters.map((chapter, i) => (
          <ProgressCard
            key={chapter.id}
            to={chapter.locked ? undefined : paths.chapter(chapter.id)}
            label={`${i + 1}장`}
            badge={
              chapter.locked && (
                <Badge tone="locked">
                  <Icon name="lock" size={12} /> 잠김
                </Badge>
              )
            }
            title={chapter.title}
            value={chapter.cleared_count}
            total={chapter.stage_count}
            meta={[
              `${chapter.cleared_count}/${chapter.stage_count} 완료`,
              <>
                <Icon name="star" size={13} className="icon-gold" /> {chapter.stars}/{chapter.max_stars}
              </>,
            ]}
          />
        ))}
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
          <ButtonLink size="lg" iconEnd="arrow" to={paths.dungeon}>
            던전으로
          </ButtonLink>
        </section>
      )}
    </main>
  );
}
