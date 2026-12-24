// 디자인 토큰 규칙(M18 AC-05). 크기·굵기·쌓임·움직임 시간은 tokens.css 변수만 쓴다
import { describe, expect, it } from "vitest";
import tokens from "./tokens.css?raw";

const styles = import.meta.glob(["../**/*.css", "!./tokens.css"], {
  query: "?raw",
  import: "default",
  eager: true,
}) as Record<string, string>;
const sources = import.meta.glob(["../**/*.tsx", "../**/*.ts", "!../**/*.test.*"], {
  query: "?raw",
  import: "default",
  eager: true,
}) as Record<string, string>;

/** 테두리·윤곽선 두께, 정렬 보정은 4px 이하라 토큰 없이 쓴다 */
const MAX_RAW_PX = 4;

function withoutComments(text: string): string {
  return text.replace(/\/\*[\s\S]*?\*\//g, "");
}

/** @media 조건 줄은 뺀다(CSS 변수는 미디어 조건에 쓸 수 없다) */
function declarationLines(css: string): string[] {
  return withoutComments(css)
    .split("\n")
    .filter((line) => !line.trim().startsWith("@media"));
}

function largePx(line: string): string[] {
  return [...line.matchAll(/(?<![\d.])(\d+(?:\.\d+)?)px/g)].filter((m) => Number(m[1]) > MAX_RAW_PX).map((m) => m[0]);
}

describe("디자인 토큰", () => {
  it("검사할 CSS가 있다", () => {
    // CSS를 나눈 파일이 모두 검사 대상이다(M19 AC-10)
    expect(Object.keys(styles)).toEqual(
      expect.arrayContaining([
        "./base.css",
        "./components.css",
        "./pages/chapter.css",
        "./pages/stage.css",
        "./pages/game.css",
        "./pages/dungeon.css",
        "./responsive.css",
      ]),
    );
  });

  it.each(Object.keys(styles))("%s: 4px보다 큰 px 값은 토큰으로", (path) => {
    const found = declarationLines(styles[path]).filter((line) => largePx(line).length > 0);
    expect(found).toEqual([]);
  });

  it.each(Object.keys(styles))("%s: 굵기·쌓임·움직임 시간은 토큰으로", (path) => {
    const lines = declarationLines(styles[path]);
    const raw = lines.filter(
      (line) =>
        /font-weight:\s*\d/.test(line) ||
        /z-index:\s*-?\d/.test(line) ||
        (/(animation|transition)\s*:/.test(line) && /(?<![\w-])\d+(\.\d+)?m?s\b/.test(line)),
    );
    expect(raw).toEqual([]);
  });

  it("편집기 테마도 토큰을 쓴다", () => {
    const theme = sources["../components/CodeEditor.tsx"];
    expect(theme).toBeDefined();
    const found = theme.split("\n").filter((line) => largePx(line).length > 0);
    expect(found).toEqual([]);
  });

  it("쓰는 변수는 모두 tokens.css에 있다", () => {
    const defined = new Set([...tokens.matchAll(/(--[\w-]+)\s*:/g)].map((m) => m[1]));
    const used = new Set<string>();
    for (const text of [...Object.values(styles), ...Object.values(sources)]) {
      for (const m of text.matchAll(/var\((--[\w-]+)/g)) used.add(m[1]);
    }
    expect([...used].filter((name) => !defined.has(name))).toEqual([]);
  });
});
