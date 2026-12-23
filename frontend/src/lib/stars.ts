/** 스테이지 최대 별(통과, 힌트 없이, 보너스). 서버 judge/stars.py의 MAX_STARS와 같다 */
export const MAX_STARS = 3;

/** 던전 방은 보너스 조건이 없어서 별 최대 = 힌트 없이 통과 = 완벽 클리어 */
export function isPerfect(stars: number): boolean {
  return stars >= MAX_STARS;
}
