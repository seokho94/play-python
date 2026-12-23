import { useEffect, useState } from "react";
import { Link } from "react-router";
import { api, errorMessage } from "../api/client";
import type { FloorDetail, RoomSummary } from "../api/types";
import { Button, ButtonLink } from "../components/Button";
import { Icon } from "../components/Icon";
import { ErrorBox, Loading } from "../components/LoadState";
import { Markdown } from "../components/Markdown";

const TYPE_LABEL: Record<string, string> = { quiz: "문제 풀이형", grid: "캐릭터 조작형" };

function stateLabel(room: RoomSummary): string {
  if (room.state === "cleared") return room.perfect ? "완벽" : "클리어";
  return room.state === "locked" ? "잠김" : "열림";
}

/** 진입 시 선택: 열린 미클리어 방 중 첫 번째, 없으면 첫 방 */
function initialSelection(rooms: RoomSummary[]): string | null {
  return (rooms.find((r) => r.state === "open") ?? rooms[0])?.id ?? null;
}

/** S08 던전 층(M15): 일반 방은 자유 순서, 보스는 일반 방을 모두 깬 뒤 */
export function FloorPage({ floorId }: { floorId: string }) {
  const [data, setData] = useState<FloorDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .floor(floorId)
      .then((d) => {
        if (cancelled) return;
        setData(d);
        setSelected(initialSelection(d.rooms));
      })
      .catch((e) => !cancelled && setError(errorMessage(e)));
    return () => {
      cancelled = true;
    };
  }, [floorId]);

  if (error)
    return (
      <main className="page">
        <ErrorBox message={error} />
        <Link to="/dungeon" className="back-link">
          <Icon name="back" size={14} /> 던전
        </Link>
      </main>
    );
  if (!data) return <Loading />;

  const room = data.rooms.find((r) => r.id === selected) ?? null;
  const normalCount = data.rooms.filter((r) => !r.is_boss).length;
  return (
    <main className="page dungeon">
      <div className="page-head">
        <Link to="/dungeon" className="back-link">
          <Icon name="back" size={14} /> 던전
        </Link>
        <h1>
          {data.number}층 {data.title}
        </h1>
      </div>
      <div className="chapter-intro">
        <Markdown text={data.intro} />
      </div>
      <ol className="stage-path">
        {data.rooms.map((r, i) => (
          <li key={r.id}>
            <Button
              className={`stage-node ${r.state}${r.perfect ? " perfect" : ""}${r.is_boss ? " boss" : ""}${
                r.id === selected ? " selected" : ""
              }`}
              onClick={() => setSelected(r.id)}
              aria-pressed={r.id === selected}
            >
              <span className="stage-no">{r.is_boss ? "보스" : i + 1}</span>
              <span className="stage-name">{r.title.replace(/^보스:\s*/, "")}</span>
              <span className="stage-state">
                {r.state === "locked" && <Icon name="lock" size={12} />}
                {stateLabel(r)}
              </span>
            </Button>
          </li>
        ))}
      </ol>
      {room && (
        <section className="card stage-summary">
          <div className="summary-info">
            <h2>
              {room.title}
              <span className="badge type">{TYPE_LABEL[room.type] ?? room.type}</span>
            </h2>
            <Markdown text={room.goal} />
            <p className="summary-state">
              {room.state === "cleared" && (room.perfect ? "완벽 클리어" : "클리어(힌트 사용). 힌트 없이 통과하면 완벽")}
              {room.state === "open" && "아직 풀지 않았다"}
              {room.state === "locked" && (
                <>
                  <Icon name="lock" size={14} /> 일반 방 {normalCount}개를 클리어하면 열린다
                </>
              )}
            </p>
          </div>
          {room.state === "locked" ? (
            <Button variant="primary" size="lg" icon="lock" disabled>
              잠김
            </Button>
          ) : (
            <ButtonLink variant="primary" size="lg" iconEnd="arrow" to={`/stages/${room.id}`}>
              {room.state === "cleared" ? "다시 도전" : "도전"}
            </ButtonLink>
          )}
        </section>
      )}
    </main>
  );
}
