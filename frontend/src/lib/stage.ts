// 챕터·층 화면이 같이 쓰는 스테이지 규칙(M18)
import type { StageState } from "../api/types";

const TYPE_LABEL: Record<string, string> = { quiz: "문제 풀이형", grid: "캐릭터 조작형" };

export function stageTypeLabel(type: string): string {
  return TYPE_LABEL[type] ?? type;
}

/** 진입 시 선택: 열린 미완료 항목 중 첫 번째, 없으면 첫 항목 */
export function firstOpen(items: { id: string; state: StageState }[]): string | null {
  return (items.find((item) => item.state === "open") ?? items[0])?.id ?? null;
}
