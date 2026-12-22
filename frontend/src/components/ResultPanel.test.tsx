import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { check, result } from "../test/fixtures";
import { ResultPanel } from "./ResultPanel";

describe("ResultPanel", () => {
  it("결과가 없으면 안내 문구", () => {
    render(<ResultPanel result={null} />);
    expect(screen.getByText("코드를 작성하고 실행하라.")).toBeTruthy();
  });

  it("에러가 있으면 에러 탭을 열고 해설과 줄 번호를 보여준다", () => {
    render(
      <ResultPanel
        result={result({
          passed: false,
          status: "error",
          error: { type: "NameError", message: "name 'hp' is not defined", line: 3 },
          error_guide: { key: "NameError", title: "이름을 찾을 수 없다", explain: "설명", hint: "힌트" },
        })}
      />,
    );
    expect(screen.getByRole("tab", { name: "에러" }).getAttribute("aria-selected")).toBe("true");
    expect(screen.getByText("이름을 찾을 수 없다")).toBeTruthy();
    expect(screen.getByText(/3번째 줄: NameError/)).toBeTruthy();
  });

  it("판정 실패는 판정 탭, 실패 조건이 먼저", () => {
    render(
      <ResultPanel
        result={result({
          passed: false,
          checks: [
            check({ id: "first-pass", passed: true }),
            check({ id: "second-fail", passed: false, message: "2번째 줄이 다르다" }),
          ],
        })}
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
        result={result({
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
        })}
      />,
    );
    expect(screen.getByText("double(2)")).toBeTruthy();
    expect(screen.getByText("None")).toBeTruthy();
  });

  it("출력 탭으로 바꿀 수 있고 잘림을 알린다", () => {
    render(<ResultPanel result={result({ stdout: "hello\n", stdout_truncated: true })} />);
    fireEvent.click(screen.getByRole("tab", { name: "출력" }));
    expect(screen.getByText("출력이 너무 길어 잘렸다")).toBeTruthy();
  });
});

describe("ResultPanel 캐릭터 조작형", () => {
  it("게임 API 탭에 함수 9개가 있다", () => {
    render(<ResultPanel result={null} showGameApi />);
    fireEvent.click(screen.getByRole("tab", { name: "게임 API" }));
    expect(screen.getAllByRole("row")).toHaveLength(10);
    expect(screen.getByText("front_is_monster()")).toBeTruthy();
  });

  it("재생 중에는 판정을 숨긴다", () => {
    render(<ResultPanel result={result({ passed: false, checks: [check({ passed: false })] })} showGameApi pending />);
    expect(screen.getByText("재생 중…")).toBeTruthy();
    expect(screen.queryByText("실패")).toBeNull();
  });
});
