import { act, fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { FIRST_HINT_MESSAGE, HintPanel } from "./HintPanel";

describe("HintPanel", () => {
  it("첫 힌트는 확인 창을 띄우고, 취소하면 열지 않는다", () => {
    const onOpen = vi.fn(async () => {});
    render(<HintPanel opened={[]} total={2} onOpen={onOpen} />);
    fireEvent.click(screen.getByRole("button", { name: /다음 힌트 열기/ }));
    expect(screen.getByText(FIRST_HINT_MESSAGE)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "취소" }));
    expect(onOpen).not.toHaveBeenCalled();
    expect(screen.queryByText(FIRST_HINT_MESSAGE)).toBeNull();
  });

  it("확인 문구를 바꿀 수 있다(M15 던전)", () => {
    render(<HintPanel opened={[]} total={1} onOpen={vi.fn(async () => {})} confirmMessage="던전 안내" />);
    fireEvent.click(screen.getByRole("button", { name: /다음 힌트 열기/ }));
    expect(screen.getByText("던전 안내")).toBeTruthy();
  });

  it("확인하면 연다", async () => {
    const onOpen = vi.fn(async () => {});
    render(<HintPanel opened={[]} total={2} onOpen={onOpen} />);
    fireEvent.click(screen.getByRole("button", { name: /다음 힌트 열기/ }));
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "힌트 열기" }));
    });
    expect(onOpen).toHaveBeenCalledOnce();
  });

  it("두 번째 힌트부터는 확인 없이 연다", async () => {
    const onOpen = vi.fn(async () => {});
    render(<HintPanel opened={["첫 힌트"]} total={2} onOpen={onOpen} />);
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "다음 힌트 열기 (2/2)" }));
    });
    expect(onOpen).toHaveBeenCalledOnce();
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("모두 열면 버튼이 없다", () => {
    render(<HintPanel opened={["a", "b"]} total={2} onOpen={vi.fn()} />);
    expect(screen.queryByRole("button")).toBeNull();
  });
});
