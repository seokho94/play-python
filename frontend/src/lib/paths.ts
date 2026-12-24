// 화면 경로(M18). 화면 코드는 경로 문자열을 직접 쓰지 않고 이 함수만 쓴다
export const paths = {
  home: "/",
  dungeon: "/dungeon",
  chapter: (chapterId: string) => `/chapters/${chapterId}`,
  lesson: (chapterId: string) => `/chapters/${chapterId}/lesson`,
  floor: (floorId: string) => `/dungeon/${floorId}`,
  stage: (stageId: string) => `/stages/${stageId}`,
} as const;

/** 라우터 경로 패턴(App.tsx) */
export const routePatterns = {
  home: paths.home,
  dungeon: paths.dungeon,
  chapter: paths.chapter(":chapterId"),
  lesson: paths.lesson(":chapterId"),
  floor: paths.floor(":floorId"),
  stage: paths.stage(":stageId"),
} as const;
