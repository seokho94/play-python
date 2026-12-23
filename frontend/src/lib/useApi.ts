import { type DependencyList, useCallback, useEffect, useState } from "react";
import { errorMessage } from "../api/client";

export interface ApiState<T> {
  data: T | null;
  error: string | null;
  /** 오류를 지우고 다시 읽는다 */
  reload: () => void;
}

/** 화면 데이터 불러오기(M18). deps가 바뀌거나 reload하면 다시 읽고, 늦게 온 이전 응답은 버린다.
 * 다시 읽는 동안과 실패한 뒤에도 마지막 data를 유지한다 */
export function useApi<T>(fetcher: () => Promise<T>, deps: DependencyList): ApiState<T> {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    fetcher().then(
      (value) => {
        if (cancelled) return;
        setData(value);
        setError(null);
      },
      (e: unknown) => {
        if (!cancelled) setError(errorMessage(e));
      },
    );
    return () => {
      cancelled = true;
    };
    // fetcher는 매 렌더 새로 만들어지므로 부르는 쪽이 deps로 다시 읽을 때를 정한다
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, attempt]);

  const reload = useCallback(() => {
    setError(null);
    setAttempt((n) => n + 1);
  }, []);

  return { data, error, reload };
}
