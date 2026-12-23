import { useEffect, useState } from "react";
import { Link } from "react-router";
import { api, errorMessage } from "../api/client";
import type { DungeonResponse } from "../api/types";
import { Icon } from "../components/Icon";
import { ErrorBox, Loading } from "../components/LoadState";

/** S07 던전 지도(M15): 층은 모두 열려 있다 */
export function DungeonPage() {
  const [data, setData] = useState<DungeonResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .dungeon()
      .then((d) => !cancelled && setData(d))
      .catch((e) => !cancelled && setError(errorMessage(e)));
    return () => {
      cancelled = true;
    };
  }, []);

  if (error)
    return (
      <main className="page">
        <ErrorBox message={error} />
        <Link to="/" className="back-link">
          <Icon name="back" size={14} /> 챕터 목록
        </Link>
      </main>
    );
  if (!data) return <Loading />;

  const { summary } = data;
  const perfect = data.floors.reduce((n, f) => n + f.rooms_perfect, 0);
  const conquered = data.floors.filter((f) => f.conquered).length;
  return (
    <main className="page dungeon">
      <div className="page-head">
        <Link to="/" className="back-link">
          <Icon name="back" size={14} /> 챕터 목록
        </Link>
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
        {data.floors.map((floor) => {
          const percent = floor.rooms_total ? (floor.rooms_cleared / floor.rooms_total) * 100 : 0;
          return (
            <Link key={floor.id} className="card chapter-card floor-card" to={`/dungeon/${floor.id}`}>
              <div className="chapter-no">
                <span>{floor.number}층</span>
                <span className="floor-badges">
                  {floor.conquered ? (
                    <span className="badge perfect">정복</span>
                  ) : (
                    floor.boss_defeated && <span className="badge boss">보스 처치</span>
                  )}
                </span>
              </div>
              <div className="chapter-title">{floor.title}</div>
              <div className="progress" aria-hidden="true">
                <span style={{ width: `${percent}%` }} />
              </div>
              <div className="chapter-meta">
                <span>
                  방 {floor.rooms_cleared}/{floor.rooms_total}
                </span>
                <span>권장: 학교 {floor.recommended_chapter}장 이후</span>
              </div>
            </Link>
          );
        })}
      </div>
    </main>
  );
}
