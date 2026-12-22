// 화면 코드에 토큰 밖 색 값이 없다(M7 AC-01). tokens.css와 game/palette.ts만 색 값을 가진다
import { describe, expect, it } from "vitest";

const files = import.meta.glob(["../**/*.tsx", "../**/*.css", "../**/*.ts", "!../**/*.test.*"], {
  query: "?raw",
  import: "default",
  eager: true,
}) as Record<string, string>;

// glob 키는 이 파일 기준 상대 경로다(같은 폴더는 "./")
const ALLOWED = ["./tokens.css", "../game/palette.ts"];
const COLOR = /#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(/;

describe("색 값은 토큰에만", () => {
  it("검사할 파일이 있고 CSS 원문을 읽는다", () => {
    expect(Object.keys(files).length).toBeGreaterThan(10);
    expect(files["./global.css"]).toContain("var(--bg)");
  });

  it.each(Object.keys(files).filter((path) => !ALLOWED.includes(path)))("%s", (path) => {
    const lines = files[path].split("\n").filter((line) => COLOR.test(line));
    expect(lines).toEqual([]);
  });
});
