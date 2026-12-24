// 페이지 전환 CSS(M13): 페이드인과 움직임 줄이기
import { describe, expect, it } from "vitest";
import css from "./base.css?raw";
import responsive from "./responsive.css?raw";

describe("페이지 전환 CSS", () => {
  it("목록 화면은 page-in, 스테이지 화면은 투명도만 바꾼다", () => {
    expect(css).toMatch(/main\.page\s*\{\s*animation:\s*page-in/);
    expect(css).toMatch(/main\.stage-page\s*\{\s*animation:\s*fade-in/);
    const fade = css.match(/@keyframes fade-in\s*\{[^}]*\}[^}]*\}/)?.[0] ?? "";
    expect(fade).not.toContain("transform");
  });

  it("움직임 줄이기 설정이면 애니메이션을 끈다", () => {
    const block = responsive.slice(responsive.indexOf("@media (prefers-reduced-motion: reduce)"));
    expect(block).toMatch(/animation:\s*none\s*!important/);
  });
});
