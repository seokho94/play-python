import { api } from "../api/client";
import { Badge } from "../components/Badge";
import { BackLink } from "../components/BackLink";
import { Loading, PageError } from "../components/LoadState";
import { ProgressCard } from "../components/ProgressCard";
import { paths } from "../lib/paths";
import { useApi } from "../lib/useApi";

const BACK = { to: paths.home, label: "챕터 목록" };

/** S07 던전 지도(M15): 층은 모두 열려 있다 */
export function DungeonPage() {
  const { data, error, reload } = useApi(() => api.dungeon(), []);

  if (error) return <PageError message={error} onRetry={reload} back={BACK} />;
  if (!data) return <Loading />;

  const { summary } = data;
  const perfect = data.floors.reduce((n, f) => n + f.rooms_perfect, 0);
  const conquered = data.floors.filter((f) => f.conquered).length;
  return (
    <main className="page dungeon">
      <div className="page-head">
        <BackLink to={BACK.to}>{BACK.label}</BackLink>
        <h1>던전</h1>
        <p className="muted">
          학교에서 배운 것을 섞어 쓰는 어려운 방들이다. 설명은 짧고 힌트는 하나뿐이다. 어느 층이든 바로 들어갈 수 있다.
        </p>
      </div>
      <p className="dungeon-record" aria-label="던전 기록">
        방 {summary.rooms_cleared}/{summary.rooms_total} · 완벽 {perfect} · 보스 {summary.bosses_defeated}/
        {summary.bosses_total} · 정복 {conquered}층
      </p>
      <div className="chapter-grid">
        {data.floors.map((floor) => (
          <ProgressCard
            key={floor.id}
            to={paths.floor(floor.id)}
            className="floor-card"
            label={`${floor.number}층`}
            badge={
              floor.conquered ? (
                <Badge tone="perfect">정복</Badge>
              ) : (
                floor.boss_defeated && <Badge tone="boss">보스 처치</Badge>
              )
            }
            title={floor.title}
            value={floor.rooms_cleared}
            total={floor.rooms_total}
            meta={[`방 ${floor.rooms_cleared}/${floor.rooms_total}`, `권장: 학교 ${floor.recommended_chapter}장 이후`]}
          />
        ))}
      </div>
    </main>
  );
}
