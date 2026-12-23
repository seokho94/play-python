import type { ReactNode } from "react";
import type { StageState } from "../api/types";
import { stageTypeLabel } from "../lib/stage";
import { Badge } from "./Badge";
import { Button, ButtonLink } from "./Button";

export interface StageNode {
  id: string;
  /** 노드 큰 글자(번호 또는 "보스") */
  no: ReactNode;
  name: string;
  state: StageState;
  /** 노드 아래 상태(별, 잠김 등) */
  status: ReactNode;
  /** 상태 밖 모양 클래스(예: "perfect boss") */
  className?: string;
}

/** 챕터·층 화면의 스테이지 노드 목록(M18). 누르면 선택만 바꾼다 */
export function StagePath({
  nodes,
  selected,
  onSelect,
}: {
  nodes: StageNode[];
  selected: string | null;
  onSelect: (id: string) => void;
}) {
  return (
    <ol className="stage-path">
      {nodes.map((node) => (
        <li key={node.id}>
          <Button
            className={["stage-node", node.state, node.className, node.id === selected && "selected"]
              .filter(Boolean)
              .join(" ")}
            onClick={() => onSelect(node.id)}
            aria-pressed={node.id === selected}
          >
            <span className="stage-no">{node.no}</span>
            <span className="stage-name">{node.name}</span>
            <span className="stage-state">{node.status}</span>
          </Button>
        </li>
      ))}
    </ol>
  );
}

interface SummaryProps {
  title: ReactNode;
  /** 제목 옆 추가 꼬리표(예: 보스) */
  badge?: ReactNode;
  type: string;
  goal: ReactNode;
  /** 요약 아래 상태 줄 */
  status: ReactNode;
  /** 시작 버튼 이동 경로. null이면 잠긴 버튼 */
  to: string | null;
  actionLabel: string;
}

/** 선택한 스테이지 요약 카드: 왼쪽 정보, 오른쪽 큰 버튼(M9) */
export function StageSummaryCard({ title, badge, type, goal, status, to, actionLabel }: SummaryProps) {
  return (
    <section className="card stage-summary">
      <div className="summary-info">
        <h2>
          {title}
          {badge}
          <Badge tone="muted">{stageTypeLabel(type)}</Badge>
        </h2>
        {goal}
        <p className="summary-state">{status}</p>
      </div>
      {to === null ? (
        <Button variant="primary" size="lg" icon="lock" disabled>
          잠김
        </Button>
      ) : (
        <ButtonLink variant="primary" size="lg" iconEnd="arrow" to={to}>
          {actionLabel}
        </ButtonLink>
      )}
    </section>
  );
}
