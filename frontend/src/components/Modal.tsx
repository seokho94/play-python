import { type ReactNode, useEffect } from "react";

interface Props {
  /** 창 이름(aria-label) */
  label: string;
  /** Escape를 누르면 부른다 */
  onEscape: () => void;
  /** 창 모양 추가 클래스(예: "success") */
  className?: string;
  children: ReactNode;
}

/** 화면의 모든 창(M18). 배경·대화 상자 역할·Escape 닫기를 한 곳에 둔다 */
export function Modal({ label, onEscape, className, children }: Props) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onEscape();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onEscape]);

  return (
    <div className="modal-backdrop">
      <div className={className ? `modal ${className}` : "modal"} role="dialog" aria-modal="true" aria-label={label}>
        {children}
      </div>
    </div>
  );
}

/** 창 아래 버튼 줄 */
export function ModalActions({ children }: { children: ReactNode }) {
  return <div className="modal-actions">{children}</div>;
}
