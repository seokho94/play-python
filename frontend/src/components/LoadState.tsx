import { useEffect, useState } from "react";
import { Button } from "./Button";

/** 이보다 빨리 끝나는 로딩은 글자를 보이지 않는다(M13). 깜빡임이 더 어색하다 */
export const LOADING_DELAY_MS = 300;
export const LOADING_TEXT = "불러오는 중…";

export function Loading() {
  const [show, setShow] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setShow(true), LOADING_DELAY_MS);
    return () => clearTimeout(timer);
  }, []);
  return (
    <div className="loading-slot" aria-busy="true">
      {show && <p className="loading">{LOADING_TEXT}</p>}
    </div>
  );
}

export function ErrorBox({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="error-box" role="alert">
      <p>{message}</p>
      {onRetry && (
        <Button onClick={onRetry}>다시 시도</Button>
      )}
    </div>
  );
}
