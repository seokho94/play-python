import { useEffect } from "react";

/** 화면 오른쪽 아래의 짧은 오류 알림(M7 정의서 4절).
 * durationMs와 onClose를 주면 그 시간 뒤 스스로 닫는다. onClose는 바뀌지 않는 함수를 넘긴다 */
export function Toast({
  message,
  durationMs,
  onClose,
}: {
  message: string;
  durationMs?: number;
  onClose?: () => void;
}) {
  useEffect(() => {
    if (durationMs === undefined || !onClose) return;
    const timer = setTimeout(onClose, durationMs);
    return () => clearTimeout(timer);
  }, [durationMs, onClose]);

  return (
    <div className="toast danger" role="status">
      {message}
    </div>
  );
}
