import { type ReactNode, useEffect, useRef } from "react";

interface Props {
  /** 창 이름(aria-label) */
  label: string;
  /** Escape를 누르면 부른다 */
  onEscape: () => void;
  /** 창 모양 추가 클래스(예: "success") */
  className?: string;
  children: ReactNode;
}

const FOCUSABLE = [
  "a[href]",
  "button:not([disabled])",
  "input:not([disabled])",
  "select:not([disabled])",
  "textarea:not([disabled])",
  '[tabindex]:not([tabindex="-1"])',
].join(",");

function focusables(root: HTMLElement): HTMLElement[] {
  return [...root.querySelectorAll<HTMLElement>(FOCUSABLE)];
}

/**
 * 화면의 모든 창(M18). 배경·대화 상자 역할·Escape 닫기·포커스(M19)를 한 곳에 둔다.
 * 처음 포커스는 창 안 `data-autofocus` 요소, 없으면 첫 요소다.
 */
export function Modal({ label, onEscape, className, children }: Props) {
  const dialog = useRef<HTMLDivElement>(null);

  // 열릴 때 창 안으로 포커스를 옮기고, 닫힐 때 열기 전 요소로 돌려준다(M19 F-01·F-04)
  useEffect(() => {
    const root = dialog.current;
    if (!root) return;
    const previous = document.activeElement;
    const target = root.querySelector<HTMLElement>("[data-autofocus]") ?? focusables(root)[0] ?? root;
    target.focus();
    return () => {
      // 열기 전 요소가 함께 사라졌으면(마지막 힌트 버튼 등) 돌려주지 않는다
      if (previous instanceof HTMLElement && previous.isConnected) previous.focus();
    };
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onEscape();
        return;
      }
      const root = dialog.current;
      if (e.key !== "Tab" || !root) return;
      // Tab이 창 밖으로 나가지 않게 가둔다(M19 F-03)
      const items = focusables(root);
      const first = items[0] ?? root;
      const last = items[items.length - 1] ?? root;
      const active = document.activeElement;
      if (!root.contains(active)) {
        e.preventDefault();
        first.focus();
      } else if (e.shiftKey && (active === first || active === root)) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && active === last) {
        e.preventDefault();
        first.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onEscape]);

  return (
    <div className="modal-backdrop">
      <div
        ref={dialog}
        className={className ? `modal ${className}` : "modal"}
        role="dialog"
        aria-modal="true"
        aria-label={label}
        tabIndex={-1}
      >
        {children}
      </div>
    </div>
  );
}

/** 창 아래 버튼 줄 */
export function ModalActions({ children }: { children: ReactNode }) {
  return <div className="modal-actions">{children}</div>;
}
