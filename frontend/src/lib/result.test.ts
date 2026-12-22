import { describe, expect, it } from "vitest";
import { check, result, runResult } from "../test/fixtures";
import { formatCall, formatValue, pickTab, sortChecks, starConditions } from "./result";

describe("sortChecks", () => {
  it("실패한 조건을 앞에 두고 순서를 유지한다", () => {
    const checks = [
      check({ id: "a", passed: true }),
      check({ id: "b", passed: false }),
      check({ id: "c", passed: true }),
      check({ id: "d", passed: false }),
    ];
    expect(sortChecks(checks).map((c) => c.id)).toEqual(["b", "d", "a", "c"]);
  });
});

describe("pickTab", () => {
  it("에러가 있으면 에러 탭", () => {
    expect(pickTab(result({ status: "error", error: { type: "NameError", message: "m", line: 1 } }))).toBe("error");
  });
  it("시간 초과도 에러 탭", () => {
    expect(pickTab(result({ status: "timeout" }))).toBe("error");
  });
  it("판정 실패는 판정 탭", () => {
    expect(pickTab(result({ passed: false, checks: [check({ passed: false })] }))).toBe("judge");
  });
  it("실행은 출력 탭, 실행 에러는 에러 탭(M8)", () => {
    expect(pickTab(runResult(), "run")).toBe("output");
    expect(pickTab(runResult({ status: "timeout" }), "run")).toBe("error");
  });
});

describe("starConditions", () => {
  it("보너스가 없으면 '보너스 조건 없음'을 체크한다", () => {
    expect(starConditions(result())).toEqual([
      { label: "통과", ok: true },
      { label: "힌트 없이", ok: true },
      { label: "보너스 조건 없음", ok: true },
    ]);
  });
  it("힌트를 열었고 보너스를 못 했으면 두 줄이 빈칸", () => {
    const r = result({
      stars: 1,
      hints_opened: 1,
      checks: [check(), check({ id: "b", bonus: true, passed: false, message: "4줄 이내" })],
    });
    expect(starConditions(r).map((c) => c.ok)).toEqual([true, false, false]);
    expect(starConditions(r)[2].label).toBe("보너스: 4줄 이내");
  });
});

describe("formatValue", () => {
  it.each([
    [null, "None"],
    [true, "True"],
    [false, "False"],
    [3, "3"],
    ["a'b", "'a\\'b'"],
    [[1, "x", null], "[1, 'x', None]"],
    [{ a: [1, 2] }, "{'a': [1, 2]}"],
  ])("%j → %s", (value, text) => {
    expect(formatValue(value)).toBe(text);
  });
  it("함수 호출 모양", () => {
    expect(formatCall("f", [1, "a"], { k: true })).toBe("f(1, 'a', k=True)");
  });
});
