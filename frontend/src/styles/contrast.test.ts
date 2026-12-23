// 디자인 토큰 대비(M7 AC-03): 글자 4.5:1, 글자가 아닌 요소 3:1(WCAG 2.1 AA)
import { describe, expect, it } from "vitest";
import { PALETTE } from "../game/palette";
import tokensCss from "./tokens.css?raw";

const tokens: Record<string, string> = Object.fromEntries(
  [...tokensCss.matchAll(/--([\w-]+):\s*(#[0-9a-fA-F]{6})\b/g)].map((m) => [m[1], m[2]]),
);

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

const TEXT = ["text", "muted", "gold", "link", "success", "danger", "bonus"];
const SURFACES = ["bg", "surface", "surface-2"];

describe("디자인 토큰 대비", () => {
  it.each(TEXT.flatMap((fg) => SURFACES.map((bg) => [fg, bg])))("글자 %s / 면 %s ≥ 4.5", (fg, bg) => {
    expect(contrast(tokens[fg], tokens[bg])).toBeGreaterThanOrEqual(4.5);
  });

  it.each([
    ["on-gold", "gold"],
    ["text", "gold-soft"],
    ["muted", "gold-soft"],
    ["text", "code-error-line"],
    ["code-keyword", "surface"],
    ["code-string", "surface"],
    ["code-number", "surface"],
    ["code-comment", "surface"],
    ["code-def", "surface"],
    ["code-comment", "surface-2"],
    ["dungeon", "bg"],
    ["dungeon", "surface"],
    ["dungeon", "surface-2"],
    ["text", "dungeon-soft"],
    ["muted", "dungeon-soft"],
    ["dungeon", "dungeon-soft"],
  ])("글자 %s / 면 %s ≥ 4.5", (fg, bg) => {
    expect(contrast(tokens[fg], tokens[bg])).toBeGreaterThanOrEqual(4.5);
  });

  it.each(SURFACES)("컨트롤 외곽선 / 면 %s ≥ 3", (bg) => {
    expect(contrast(tokens["border-strong"], tokens[bg])).toBeGreaterThanOrEqual(3);
  });
});

describe("편집기 선택 표시(M14)", () => {
  const activeAlpha = () => {
    const match = tokensCss.match(/--code-active-line:\s*#ffffff([0-9a-fA-F]{2})\b/);
    return match ? parseInt(match[1], 16) / 255 : NaN;
  };
  // 흰색을 alpha만큼 겹친 색
  const lighten = (hex: string, alpha: number) =>
    "#" +
    [1, 3, 5]
      .map((i) => Math.round(parseInt(hex.slice(i, i + 2), 16) * (1 - alpha) + 255 * alpha))
      .map((v) => v.toString(16).padStart(2, "0"))
      .join("");

  it("선택 / 편집기 배경 ≥ 1.8", () => {
    expect(contrast(tokens["code-selection"], tokens["surface"])).toBeGreaterThanOrEqual(1.8);
  });

  it("커서 줄에서도: 선택 + 커서 줄 / 배경 + 커서 줄 ≥ 1.8", () => {
    const a = activeAlpha();
    expect(contrast(lighten(tokens["code-selection"], a), lighten(tokens["surface"], a))).toBeGreaterThanOrEqual(1.8);
  });

  it.each(["text", "code-keyword", "code-string", "code-def"])("글자 %s / 선택 ≥ 4.5", (fg) => {
    expect(contrast(tokens[fg], tokens["code-selection"])).toBeGreaterThanOrEqual(4.5);
  });

  it("커서 줄은 흰색 반투명이라 선택을 덮지 않는다", () => {
    expect(activeAlpha()).toBeGreaterThan(0);
    expect(activeAlpha()).toBeLessThanOrEqual(0x20 / 255);
  });
});

describe("게임 색 대비", () => {
  it.each(["wall", "exit", "coin", "monster", "hero"] as const)("%s / 바닥 ≥ 3", (name) => {
    expect(contrast(PALETTE[name], PALETTE.floor)).toBeGreaterThanOrEqual(3);
  });
});
