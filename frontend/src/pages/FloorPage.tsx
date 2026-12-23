import { useState } from "react";
import { api } from "../api/client";
import type { RoomSummary } from "../api/types";
import { BackLink } from "../components/BackLink";
import { BossBadge } from "../components/Badge";
import { Icon } from "../components/Icon";
import { Loading, PageError } from "../components/LoadState";
import { Markdown } from "../components/Markdown";
import { StagePath, StageSummaryCard, type StageNode } from "../components/StagePath";
import { paths } from "../lib/paths";
import { firstOpen } from "../lib/stage";
import { useApi } from "../lib/useApi";

const BACK = { to: paths.dungeon, label: "던전" };

function stateLabel(room: RoomSummary): string {
  if (room.state === "cleared") return room.perfect ? "완벽" : "클리어";
  return room.state === "locked" ? "잠김" : "열림";
}

function roomNode(room: RoomSummary, index: number): StageNode {
  return {
    id: room.id,
    no: room.is_boss ? "보스" : index + 1,
    name: room.title,
    state: room.state,
    className: [room.perfect && "perfect", room.is_boss && "boss"].filter(Boolean).join(" "),
    status: (
      <>
        {room.state === "locked" && <Icon name="lock" size={12} />}
        {stateLabel(room)}
      </>
    ),
  };
}

function summaryStatus(room: RoomSummary, normalCount: number) {
  if (room.state === "cleared") return room.perfect ? "완벽 클리어" : "클리어(힌트 사용). 힌트 없이 통과하면 완벽";
  if (room.state === "open") return "아직 풀지 않았다";
  return (
    <>
      <Icon name="lock" size={14} /> 일반 방 {normalCount}개를 클리어하면 열린다
    </>
  );
}

/** S08 던전 층(M15): 일반 방은 자유 순서, 보스는 일반 방을 모두 깬 뒤 */
export function FloorPage({ floorId }: { floorId: string }) {
  const { data, error, reload } = useApi(() => api.floor(floorId), [floorId]);
  const [picked, setPicked] = useState<string | null>(null);

  if (error) return <PageError message={error} onRetry={reload} back={BACK} />;
  if (!data) return <Loading />;

  const selected = picked ?? firstOpen(data.rooms);
  const room = data.rooms.find((r) => r.id === selected) ?? null;
  const normalCount = data.rooms.filter((r) => !r.is_boss).length;
  return (
    <main className="page dungeon">
      <div className="page-head">
        <BackLink to={BACK.to}>{BACK.label}</BackLink>
        <h1>
          {data.number}층 {data.title}
        </h1>
      </div>
      <div className="chapter-intro">
        <Markdown text={data.intro} />
      </div>
      <StagePath nodes={data.rooms.map(roomNode)} selected={selected} onSelect={setPicked} />
      {room && (
        <StageSummaryCard
          title={room.title}
          badge={room.is_boss && <BossBadge />}
          type={room.type}
          goal={<Markdown text={room.goal} />}
          status={summaryStatus(room, normalCount)}
          to={room.state === "locked" ? null : paths.stage(room.id)}
          actionLabel={room.state === "cleared" ? "다시 도전" : "도전"}
        />
      )}
    </main>
  );
}
