import { describe, expect, it } from "vitest";
import { check, result, runResult } from "../test/fixtures";
import {
  SUBMIT_CODE_CHANGED,
  SUBMIT_NEED_RUN,
  callExample,
  caseCall,
  formatCall,
  formatValue,
  showValue,
  pickTab,
  sortChecks,
  starConditions,
  submitBlock,
} from "./result";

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

describe("서버 Python 표기(M11)", () => {
  it("args_repr이 있으면 그것으로 호출 모양을 만든다", () => {
    expect(caseCall("f", { args: [6], kwargs: {}, args_repr: "6.0" })).toBe("f(6.0)");
    expect(caseCall("f", { args: [6], kwargs: {} })).toBe("f(6)");
  });

  it("repr이 있으면 그대로, 없으면 값을 바꾼다", () => {
    expect(showValue("2.0", 2)).toBe("2.0");
    expect(showValue(undefined, 2)).toBe("2");
    expect(showValue(null, null)).toBe("None");
  });

  it("호출 예시는 첫 함수 테스트의 첫 공개 케이스", () => {
    const output = { id: "o", kind: "output" as const, bonus: false, expected: "1" };
    const func = {
      id: "f",
      kind: "function" as const,
      bonus: false,
      name: "average",
      cases: [{ args: [80, 90], kwargs: {}, expected: 85, args_repr: "80, 90", expected_repr: "85.0" }],
    };
    expect(callExample([output, func])).toBe("print(average(80, 90))");
    expect(callExample([output])).toBeNull();
  });
});

describe("submitBlock(M9: 실행한 뒤에만 제출)", () => {
  it("실행 전에는 막는다", () => {
    expect(submitBlock(null, "print(1)")).toBe(SUBMIT_NEED_RUN);
  });
  it("실행 뒤 코드를 고치면 막는다", () => {
    expect(submitBlock("print(1)", "print(2)")).toBe(SUBMIT_CODE_CHANGED);
  });
  it("지금 코드로 실행했으면 열린다", () => {
    expect(submitBlock("print(1)", "print(1)")).toBeNull();
  });
});
