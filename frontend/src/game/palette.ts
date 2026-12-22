// 게임 화면 색(M7 정의서 5절). 캐릭터·동전·몬스터·출구·벽은 바닥 대비 3:1 이상(contrast.test.ts)
export const PALETTE = {
  floor: "#202848",
  floorLine: "#2a3358",
  wall: "#6270ab",
  wallTop: "#8590c8",
  wallShade: "#4a5688",
  exit: "#4cc38a",
  exitGlow: "#4cc38a66",
  coin: "#f2c14e",
  coinShine: "#fff3c4",
  monster: "#ff6b6b",
  monsterEye: "#ffffff",
  monsterPupil: "#141a2e",
  hero: "#8ab4ff",
  heroHat: "#b79cff",
  heroOutline: "#141a2e",
} as const;
