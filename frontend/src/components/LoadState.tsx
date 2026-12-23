import { useEffect, useState } from "react";
import { BackLink } from "./BackLink";
import { Button } from "./Button";
import { Callout } from "./Callout";

/** 이보다 빨리 끝나는 로딩은 글자를 보이지 않는다(M13). 깜빡임이 더 어색하다 */
export const LOADING_DELAY_MS = 300;
export const LOADING_TEXT = "불러오는 중…";

/** compact: 카드 안처럼 좁은 자리(여백 없음) */
export function Loading({ compact = false }: { compact?: boolean }) {
  const [show, setShow] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setShow(true), LOADING_DELAY_MS);
    return () => clearTimeout(timer);
  }, []);
  return (
    <div className="loading-slot" aria-busy="true">
      {show && <p className={compact ? "loading compact" : "loading"}>{LOADING_TEXT}</p>}
    </div>
  );
}

export function ErrorBox({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <Callout tone="danger" role="alert" className="error-box">
      <p>{message}</p>
      {onRetry && <Button onClick={onRetry}>다시 시도</Button>}
    </Callout>
  );
}

/** 화면을 불러오지 못했을 때: 오류 상자, 다시 시도, 돌아가기(M18) */
export function PageError({
  message,
  onRetry,
  back,
}: {
  message: string;
  onRetry?: () => void;
  back?: { to: string; label: string };
}) {
  return (
    <main className="page">
      <ErrorBox message={message} onRetry={onRetry} />
      {back && <BackLink to={back.to}>{back.label}</BackLink>}
    </main>
  );
}
