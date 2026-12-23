// 던전 기록·문구(M15 정의서 4·6절). 화면 컴포넌트는 이 함수의 결과를 그리기만 한다
import type { FloorResult, SubmissionResult } from "../api/types";
import { isPerfect } from "./stars";

export type RoomRecord = "none" | "cleared" | "perfect";

export const RECORD_LABEL: Record<RoomRecord, string> = { none: "기록 없음", cleared: "클리어", perfect: "완벽" };

/** 던전 방은 보너스 조건이 없어서 별 3 = 힌트 없이 통과 = 완벽 클리어 */
export function roomRecord(cleared: boolean, bestStars: number): RoomRecord {
  if (!cleared && bestStars === 0) return "none";
  return isPerfect(bestStars) ? "perfect" : "cleared";
}

export const DUNGEON_HINT_MESSAGE = "힌트를 열면 이 방은 완벽 클리어를 받을 수 없다. 이미 받은 기록은 그대로다.";

export function dungeonTitle(result: SubmissionResult): string {
  if (result.is_boss) return "보스 처치";
  return isPerfect(result.stars) ? "완벽 클리어" : "방 클리어";
}

/** 보스 처치 창의 등급 한 줄 */
export function dungeonGrade(stars: number): string {
  return isPerfect(stars) ? "완벽 클리어" : "클리어";
}

export function dungeonConditions(result: SubmissionResult): { label: string; ok: boolean }[] {
  return [
    { label: "통과", ok: result.passed },
    { label: "힌트 없이", ok: result.hints_opened === 0 },
  ];
}

/** 성공 창의 층 기록 한 줄 */
export function floorLine(floor: FloorResult): string {
  if (floor.conquered) return `${floor.number}층 정복`;
  if (floor.boss_defeated) return `${floor.number}층 보스 처치`;
  return `${floor.number}층 방 ${floor.rooms_cleared}/${floor.rooms_total}`;
}

/** 숨은 맵 안내(M16): 맵은 보여주지 않고 장 수만 알린다 */
export function hiddenMapsText(count: number): string {
  return `숨은 맵 ${count}장에서도 같은 코드로 통과해야 한다`;
}

/** 효율 문제 안내(M17). 효율 문제가 아니면 null */
export function efficiencyText(efficiency: boolean, timeLimitSec: number): string | null {
  if (!efficiency) return null;
  return `큰 숨은 입력이 있다 · 시간 제한 ${timeLimitSec}초. 느린 방법은 시간 안에 끝나지 않는다`;
}
