import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { RunResult, SubmissionResult } from "../api/types";
import { check, result, runResult } from "../test/fixtures";
import {
  CALL_HINT_MESSAGE,
  EMPTY_MESSAGE,
  MISCONCEPTION_TITLE,
  RUN_JUDGE_MESSAGE,
  RUN_ONLY_MESSAGE,
  ResultPanel,
} from "./ResultPanel";

const submitted = (r: SubmissionResult) => ({ kind: "submit" as const, attempt: 1, result: r });
const ran = (r: RunResult) => ({ kind: "run" as const, attempt: 1, result: r });

describe("ResultPanel 제출 결과", () => {
  it("결과가 없으면 안내 문구", () => {
    render(<ResultPanel outcome={null} />);
    expect(screen.getByText(EMPTY_MESSAGE)).toBeTruthy();
  });

  it("에러가 있으면 에러 탭을 열고 해설과 줄 번호를 보여준다", () => {
    render(
      <ResultPanel
        outcome={submitted(
          result({
            passed: false,
            status: "error",
            error: { type: "NameError", message: "name 'hp' is not defined", line: 3 },
            error_guide: { key: "NameError", title: "이름을 찾을 수 없다", explain: "설명", hint: "힌트" },
          }),
        )}
      />,
    );
    expect(screen.getByRole("tab", { name: "에러" }).getAttribute("aria-selected")).toBe("true");
    expect(screen.getByText("이름을 찾을 수 없다")).toBeTruthy();
    expect(screen.getByText(/3번째 줄: NameError/)).toBeTruthy();
    expect(screen.getByText("제출 결과")).toBeTruthy();
  });

  it("판정 실패는 판정 탭, 실패 조건이 먼저", () => {
    render(
      <ResultPanel
        outcome={submitted(
          result({
            passed: false,
            checks: [
              check({ id: "first-pass", passed: true }),
              check({ id: "second-fail", passed: false, message: "2번째 줄이 다르다" }),
            ],
          }),
        )}
      />,
    );
    expect(screen.getByRole("tab", { name: "판정" }).getAttribute("aria-selected")).toBe("true");
    const ids = screen.getAllByText(/first-pass|second-fail/).map((el) => el.textContent);
    expect(ids).toEqual(["second-fail", "first-pass"]);
  });

  it("함수 테스트 케이스를 Python 표기로 보여준다", () => {
    render(
      <ResultPanel
        functionName={() => "double"}
        outcome={submitted(
          result({
            passed: false,
            checks: [
              check({
                id: "f",
                kind: "function",
                passed: false,
                message: "테스트 2개 중 0개 통과",
                cases: [{ index: 0, args: [2], kwargs: {}, expected: 4, actual: null, passed: false, error: null }],
              }),
            ],
          }),
        )}
      />,
    );
    expect(screen.getByText("double(2)")).toBeTruthy();
    expect(screen.getByText("None")).toBeTruthy();
  });

  it("출력 탭으로 바꿀 수 있고 잘림을 알린다", () => {
    render(<ResultPanel outcome={submitted(result({ stdout: "hello\n", stdout_truncated: true }))} />);
    fireEvent.click(screen.getByRole("tab", { name: "출력" }));
    expect(screen.getByText("출력이 너무 길어 잘렸다")).toBeTruthy();
  });
});

describe("ResultPanel 실행 결과(M8)", () => {
  it("출력 탭을 먼저 열고 실행 결과임을 표시한다", () => {
    render(<ResultPanel outcome={ran(runResult({ stdout: "안녕\n" }))} />);
    expect(screen.getByRole("tab", { name: "출력" }).getAttribute("aria-selected")).toBe("true");
    expect(screen.getByText("안녕")).toBeTruthy();
    expect(screen.getByText("실행 결과")).toBeTruthy();
  });

  it("판정 탭은 제출하라고 안내한다", () => {
    render(<ResultPanel outcome={ran(runResult())} />);
    fireEvent.click(screen.getByRole("tab", { name: "판정" }));
    expect(screen.getByText(RUN_JUDGE_MESSAGE)).toBeTruthy();
  });

  it("에러가 있으면 에러 탭", () => {
    render(
      <ResultPanel
        outcome={ran(runResult({ status: "error", error: { type: "SyntaxError", message: "m", line: 1 } }))}
      />,
    );
    expect(screen.getByRole("tab", { name: "에러" }).getAttribute("aria-selected")).toBe("true");
  });
});

describe("ResultPanel 함수 실행 안내(M11)", () => {
  const hint = "print(average(80, 90))";
  const nameError = { type: "NameError", message: "m", line: 1 };

  it("실행 출력이 비면 안내와 호출 예시를 보여준다", () => {
    render(<ResultPanel outcome={ran(runResult({ stdout: "" }))} callHint={hint} />);
    expect(screen.getByText(CALL_HINT_MESSAGE)).toBeTruthy();
    expect(screen.getByText(hint)).toBeTruthy();
  });

  it.each([
    ["출력이 있으면", ran(runResult({ stdout: "1\n" })), hint],
    ["에러가 있으면", ran(runResult({ status: "error", error: nameError })), hint],
    ["제출이면", submitted(result({ stdout: "" })), hint],
    ["함수 테스트가 없으면", ran(runResult({ stdout: "" })), null],
  ])("%s 안내가 없다", (_, outcome, callHint) => {
    render(<ResultPanel outcome={outcome} callHint={callHint} />);
    fireEvent.click(screen.getByRole("tab", { name: "출력" }));
    expect(screen.queryByText(CALL_HINT_MESSAGE)).toBeNull();
  });
});

describe("ResultPanel 값 표시(M11)", () => {
  it("서버의 Python 표기로 호출·기대값·실제값을 보여준다", () => {
    const divCase = {
      index: 0,
      args: [6, 3],
      kwargs: {},
      expected: 2,
      actual: 3,
      passed: false,
      error: null,
      args_repr: "6, 3",
      expected_repr: "2.0",
      actual_repr: "3",
    };
    const failed = result({ passed: false, checks: [check({ id: "div", passed: false, cases: [divCase] })] });
    render(<ResultPanel outcome={submitted(failed)} functionName={() => "safe_divide"} />);
    expect(screen.getByText("safe_divide(6, 3)")).toBeTruthy();
    expect(screen.getByText("2.0")).toBeTruthy();
    expect(screen.getByText("3")).toBeTruthy();
  });
});

describe("ResultPanel 캐릭터 조작형", () => {
  it("게임 API 탭에 함수 9개가 있다", () => {
    render(<ResultPanel outcome={null} showGameApi />);
    fireEvent.click(screen.getByRole("tab", { name: "게임 API" }));
    expect(screen.getAllByRole("row")).toHaveLength(10);
    expect(screen.getByText("front_is_monster()")).toBeTruthy();
  });

  it("재생 중에는 결과를 숨긴다", () => {
    render(
      <ResultPanel outcome={submitted(result({ passed: false, checks: [check({ passed: false })] }))} showGameApi pending />,
    );
    expect(screen.getByText("재생 중…")).toBeTruthy();
    expect(screen.queryByText("실패")).toBeNull();
  });
});

describe("ResultPanel 실행만(M20 예측 스테이지)", () => {
  it("제출 안내와 판정 탭이 없다", () => {
    const { rerender } = render(<ResultPanel outcome={null} runOnly />);
    expect(screen.getByText(RUN_ONLY_MESSAGE)).toBeTruthy();
    rerender(<ResultPanel outcome={ran(runResult())} runOnly />);
    expect(screen.getByRole("tab", { name: "출력" })).toBeTruthy();
    expect(screen.queryByRole("tab", { name: "판정" })).toBeNull();
  });
});

describe("ResultPanel 오개념(M23)", () => {
  const sortAssign = {
    key: "mutating-assign",
    title: "리스트 메서드의 결과를 다시 받았다",
    explain: "`sort()`는 `None`을 돌려준다.",
    hint: "메서드만 부른다.",
    line: 2,
  };

  it("실행 결과에 오개념이 있으면 출력 탭 위에 제목·줄·설명·힌트를 보인다", () => {
    render(<ResultPanel outcome={ran(runResult({ stdout: "None\n", misconceptions: [sortAssign] }))} />);
    expect(screen.getByRole("tab", { name: "출력" }).getAttribute("aria-selected")).toBe("true");
    expect(screen.getByText(MISCONCEPTION_TITLE)).toBeTruthy();
    expect(screen.getByText("리스트 메서드의 결과를 다시 받았다")).toBeTruthy();
    expect(screen.getByText(/2번째 줄/)).toBeTruthy();
    expect(screen.getByText("sort()").tagName).toBe("CODE");
    expect(screen.getByText(/힌트: 메서드만 부른다/)).toBeTruthy();
  });

  it("탭을 바꿔도 보이고 처음 탭은 그대로다", () => {
    render(
      <ResultPanel
        outcome={submitted(
          result({ passed: false, stars: 0, checks: [check({ passed: false })], misconceptions: [sortAssign] }),
        )}
      />,
    );
    expect(screen.getByRole("tab", { name: "판정" }).getAttribute("aria-selected")).toBe("true");
    expect(screen.getByText(MISCONCEPTION_TITLE)).toBeTruthy();
    fireEvent.click(screen.getByRole("tab", { name: "출력" }));
    expect(screen.getByText(MISCONCEPTION_TITLE)).toBeTruthy();
  });

  it("오개념이 없거나 필드가 없는 옛 기록이면 상자를 그리지 않는다", () => {
    const { container, rerender } = render(<ResultPanel outcome={ran(runResult({ misconceptions: [] }))} />);
    expect(container.querySelector(".misconceptions")).toBeNull();
    rerender(<ResultPanel outcome={ran(runResult())} />);
    expect(container.querySelector(".misconceptions")).toBeNull();
  });

  it("줄 번호가 없으면 줄 표시를 빼고, 여러 개를 순서대로 보인다", () => {
    const second = { ...sortAssign, key: "or-constant", title: "or 뒤에 값만 썼다", line: null };
    render(<ResultPanel outcome={ran(runResult({ misconceptions: [sortAssign, second] }))} />);
    const titles = screen.getAllByText(/리스트 메서드|or 뒤에/).map((e) => e.textContent);
    expect(titles).toEqual(["리스트 메서드의 결과를 다시 받았다", "or 뒤에 값만 썼다"]);
    expect(screen.getAllByText(/번째 줄/)).toHaveLength(1);
  });
});
