import type { ReactNode } from "react";
import { Icon } from "./Icon";

export type BadgeTone = "pass" | "fail" | "bonus" | "locked" | "boss" | "perfect" | "muted";

/** 둥근 테두리 꼬리표(M18). 글자색과 테두리는 tone이 정한다 */
export function Badge({ tone, children }: { tone: BadgeTone; children: ReactNode }) {
  return <span className={`badge ${tone}`}>{children}</span>;
}

export const PASS_LABEL = "통과";
export const FAIL_LABEL = "실패";

/** 통과·실패 꼬리표. icon이면 체크·X 아이콘을 붙인다 */
export function PassBadge({ passed, icon = false }: { passed: boolean; icon?: boolean }) {
  return (
    <Badge tone={passed ? "pass" : "fail"}>
      {icon && <Icon name={passed ? "check" : "x"} size={12} />}
      {passed ? PASS_LABEL : FAIL_LABEL}
    </Badge>
  );
}

/** 던전 보스 방 꼬리표(M18: 제목 접두어 대신) */
export function BossBadge() {
  return <Badge tone="boss">보스</Badge>;
}
