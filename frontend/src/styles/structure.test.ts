// CSS 파일 나누기(M19 AC-08). 불러오는 순서는 index.css 한 곳에서 정한다
import { describe, expect, it } from "vitest";
import main from "../main.tsx?raw";
import index from "./index.css?raw";

const styles = import.meta.glob(["../**/*.css"], { query: "?raw", import: "default", eager: true }) as Record<
  string,
  string
>;

// 던전 규칙이 챕터·창 규칙을, 좁은 화면 규칙이 모든 규칙을 덮어쓰는 순서다
const ORDER = [
  "./base.css",
  "./components.css",
  "./pages/chapter.css",
  "./pages/stage.css",
  "./pages/game.css",
  "./pages/dungeon.css",
  "./responsive.css",
];

describe("CSS 파일", () => {
  it("global.css는 없고 index.css가 정한 순서로 모두 불러온다", () => {
    expect(styles["./global.css"]).toBeUndefined();
    const imports = [...index.matchAll(/@import\s+"([^"]+)"/g)].map((m) => m[1]);
    expect(imports).toEqual(ORDER);
    const files = Object.keys(styles).filter((path) => path !== "./tokens.css" && path !== "./index.css");
    expect(files.sort()).toEqual([...ORDER].sort());
  });

  it("main.tsx는 화면 CSS로 tokens.css와 index.css만 불러온다", () => {
    const local = [...main.matchAll(/import\s+"(\.\/styles\/[^"]+\.css)"/g)].map((m) => m[1]);
    expect(local).toEqual(["./styles/tokens.css", "./styles/index.css"]);
  });

  it("좁은 화면 규칙은 responsive.css에만 있다", () => {
    const owners = Object.keys(styles).filter((path) => /@media\s*\(max-width/.test(styles[path]));
    expect(owners).toEqual(["./responsive.css"]);
  });
});
