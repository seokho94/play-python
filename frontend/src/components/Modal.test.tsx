// 창 포커스(M19 AC-05~07)
import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { result } from "../test/fixtures";
import { Button } from "./Button";
import { ConfirmModal } from "./ConfirmModal";
import { Modal, ModalActions } from "./Modal";
import { SuccessModal } from "./SuccessModal";

function ThreeButtons({ autofocus = false }: { autofocus?: boolean }) {
  return (
    <Modal label="창" onEscape={vi.fn()}>
      <ModalActions>
        <Button>첫째</Button>
        <Button data-autofocus={autofocus || undefined}>둘째</Button>
        <Button>셋째</Button>
      </ModalActions>
    </Modal>
  );
}

/** 창을 여는 버튼과, 창 안에서 여는 버튼을 지우는 동작 */
function Opener() {
  const [open, setOpen] = useState(false);
  const [keepOpener, setKeepOpener] = useState(true);
  return (
    <>
      {keepOpener && <Button onClick={() => setOpen(true)}>열기</Button>}
      {open && (
        <Modal label="창" onEscape={() => setOpen(false)}>
          <Button onClick={() => setOpen(false)}>닫기</Button>
          <Button
            onClick={() => {
              setKeepOpener(false);
              setOpen(false);
            }}
          >
            지우고 닫기
          </Button>
        </Modal>
      )}
    </>
  );
}

const button = (name: string) => screen.getByRole("button", { name });

describe("Modal 포커스", () => {
  it("처음 포커스는 data-autofocus 요소, 없으면 첫 요소", () => {
    const { unmount } = render(<ThreeButtons autofocus />);
    expect(document.activeElement).toBe(button("둘째"));
    unmount();
    render(<ThreeButtons />);
    expect(document.activeElement).toBe(button("첫째"));
  });

  it("포커스할 요소가 없으면 창 자신에 포커스", () => {
    render(
      <Modal label="빈 창" onEscape={vi.fn()}>
        <p>내용</p>
      </Modal>,
    );
    expect(document.activeElement).toBe(screen.getByRole("dialog"));
  });

  it("확인 창은 취소, 성공 창은 주 버튼에 처음 포커스", () => {
    const { unmount } = render(<ConfirmModal message="열까?" confirmLabel="열기" onConfirm={vi.fn()} onCancel={vi.fn()} />);
    expect(document.activeElement).toBe(button("취소"));
    unmount();
    render(<SuccessModal result={result()} nextLabel="다음 스테이지 →" onNext={vi.fn()} onRetry={vi.fn()} />);
    expect(document.activeElement).toBe(button("다음 스테이지 →"));
  });

  it("던전 성공 창도 주 버튼에 처음 포커스", () => {
    render(
      <SuccessModal result={result({ area: "dungeon", stars: 3 })} nextLabel="다음 방 →" onNext={vi.fn()} onRetry={vi.fn()} onFloor={vi.fn()} />,
    );
    expect(document.activeElement).toBe(button("다음 방 →"));
  });

  it("Tab은 창 안에서 돈다", () => {
    render(<ThreeButtons />);
    button("셋째").focus();
    fireEvent.keyDown(window, { key: "Tab" });
    expect(document.activeElement).toBe(button("첫째"));
    fireEvent.keyDown(window, { key: "Tab", shiftKey: true });
    expect(document.activeElement).toBe(button("셋째"));
  });

  it("중간 요소의 Tab은 브라우저에 맡긴다", () => {
    render(<ThreeButtons />);
    button("둘째").focus();
    const event = new KeyboardEvent("keydown", { key: "Tab", cancelable: true });
    window.dispatchEvent(event);
    expect(event.defaultPrevented).toBe(false);
  });

  it("포커스가 창 밖에 있으면 Tab이 창 첫 요소로 온다", () => {
    render(
      <>
        <input aria-label="밖" />
        <ThreeButtons />
      </>,
    );
    screen.getByLabelText("밖").focus();
    fireEvent.keyDown(window, { key: "Tab" });
    expect(document.activeElement).toBe(button("첫째"));
  });

  it("닫히면 열기 전 요소로 포커스를 돌려준다", () => {
    render(<Opener />);
    button("열기").focus();
    fireEvent.click(button("열기"));
    expect(document.activeElement).toBe(button("닫기"));
    fireEvent.click(button("닫기"));
    expect(document.activeElement).toBe(button("열기"));
    fireEvent.click(button("열기"));
    fireEvent.keyDown(window, { key: "Escape" });
    expect(document.activeElement).toBe(button("열기"));
  });

  it("열기 전 요소가 사라졌으면 돌려주지 않는다", () => {
    render(<Opener />);
    button("열기").focus();
    fireEvent.click(button("열기"));
    fireEvent.click(button("지우고 닫기"));
    expect(screen.queryByRole("button", { name: "열기" })).toBeNull();
    expect(document.activeElement).toBe(document.body);
  });
});
