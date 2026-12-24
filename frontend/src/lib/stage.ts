// 챕터·층 화면이 같이 쓰는 스테이지 규칙(M18)
import type { Area, StageState } from "../api/types";
import { paths } from "./paths";

const TYPE_LABEL: Record<string, string> = { quiz: "문제 풀이형", grid: "캐릭터 조작형", predict: "예측" };

export function stageTypeLabel(type: string): string {
  return TYPE_LABEL[type] ?? type;
}

/** 진입 시 선택: 열린 미완료 항목 중 첫 번째, 없으면 첫 항목 */
export function firstOpen(items: { id: string; state: StageState }[]): string | null {
  return (items.find((item) => item.state === "open") ?? items[0])?.id ?? null;
}

/** 성공 창 "다음" 버튼의 글자와 이동할 곳. 학교·던전·예측 화면이 같이 쓴다 */
export function nextStep(area: Area, next: string | null, nextNewChapter: boolean): { label: string; path: string } {
  if (area === "dungeon") {
    return next ? { label: "다음 방 →", path: paths.stage(next) } : { label: "던전 지도로", path: paths.dungeon };
  }
  if (!next) return { label: "처음으로", path: paths.home };
  return { label: nextNewChapter ? "다음 챕터 →" : "다음 스테이지 →", path: paths.stage(next) };
}
