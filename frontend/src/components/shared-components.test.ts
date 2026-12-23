// 공통 컴포넌트·경로 규칙(M18 AC-01, AC-03, AC-04). 화면이 같은 모양을 직접 다시 만들지 않는다
import { describe, expect, it } from "vitest";

const sources = import.meta.glob(["../**/*.tsx", "../**/*.ts", "!../**/*.test.*"], {
  query: "?raw",
  import: "default",
  eager: true,
}) as Record<string, string>;

/** pattern이 나오는 파일 중 allowed 밖의 것 */
function filesWith(pattern: RegExp, allowed: string[]): string[] {
  return Object.keys(sources).filter((path) => pattern.test(sources[path]) && !allowed.includes(path));
}

describe("공통 컴포넌트만 쓴다", () => {
  it("검사할 파일이 있다", () => {
    expect(Object.keys(sources)).toContain("./Modal.tsx");
  });

  it.each([
    ["창 배경", /modal-backdrop/, ["./Modal.tsx"]],
    ["Escape 처리", /"Escape"/, ["./Modal.tsx"]],
    ["배지", /["`]badge[ "`]/, ["./Badge.tsx"]],
    ["돌아가기 링크", /back-link/, ["./BackLink.tsx"]],
    ["진행 막대", /className="progress"/, ["./ProgressCard.tsx"]],
    ["안내 상자", /"callout"/, ["./Callout.tsx"]],
    ["별 하나를 Stars로 흉내", /<Stars[^>]*max=\{1\}/, []],
    ["로딩 글자 직접 쓰기", /불러오는 중/, ["./LoadState.tsx"]],
    ["불러오기 취소 패턴", /let cancelled = false/, ["../lib/useApi.ts", "./SummaryContext.tsx"]],
  ] as const)("%s", (_name, pattern, allowed) => {
    expect(filesWith(pattern, [...allowed])).toEqual([]);
  });
});

describe("하드 코딩하지 않는다", () => {
  it.each([
    ["스테이지 경로", /["`]\/stages\//],
    ["챕터 경로", /["`]\/chapters\//],
    ["던전 경로", /["`]\/dungeon/],
    ["스테이지 ID 모양으로 챕터 판단", /split\("-"\)/],
    ["콘텐츠 제목 접두어", /보스:/],
  ] as const)("%s는 lib/paths.ts 밖에 없다", (_name, pattern) => {
    // api/client.ts의 경로는 화면 주소가 아니라 API 주소다
    expect(filesWith(pattern, ["../lib/paths.ts", "../api/client.ts"])).toEqual([]);
  });
});
