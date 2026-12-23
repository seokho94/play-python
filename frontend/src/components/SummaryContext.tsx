import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { api } from "../api/client";
import type { Me } from "../api/types";

interface Summary {
  displayName: string;
  totalStars: number;
}

interface SummaryValue {
  summary: Summary | null;
  /** 현재 사용자(M5). 읽기 전이나 실패하면 null */
  me: Me | null;
  /** 첫 사용자 확인이 끝났는가. 그 전에는 화면 요청을 보내지 않는다 */
  ready: boolean;
  refresh: () => void;
}

const SummaryContext = createContext<SummaryValue>({ summary: null, me: null, ready: true, refresh: () => {} });

/** 상단 바의 사용자·별점 합계. 제출 성공 뒤 refresh로 다시 읽는다. */
export function SummaryProvider({ children }: { children: ReactNode }) {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [me, setMe] = useState<Me | null>(null);
  const [ready, setReady] = useState(false);
  const [version, setVersion] = useState(0);
  // StrictMode는 effect를 두 번 돌린다. 쿠키 없는 요청이 둘이면 게스트가 둘 생기므로 요청 하나를 같이 쓴다
  const meRequest = useRef<Promise<Me> | null>(null);

  // 세션 쿠키를 먼저 받아야 첫 화면의 요청들이 게스트를 여럿 만들지 않는다(M5)
  useEffect(() => {
    let cancelled = false;
    meRequest.current ??= api.me();
    meRequest.current
      .then((data) => {
        if (!cancelled) setMe(data);
      })
      .catch(() => {
        // 실패해도 화면은 띄운다. 이후 요청이 게스트를 만든다
      })
      .finally(() => {
        if (!cancelled) setReady(true);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!ready) return;
    let cancelled = false;
    api
      .chapters()
      .then((data) => {
        if (!cancelled) setSummary({ displayName: data.user.display_name, totalStars: data.total_stars });
      })
      .catch(() => {
        // 상단 바는 실패해도 화면을 막지 않는다
      });
    return () => {
      cancelled = true;
    };
  }, [ready, version]);

  const refresh = useCallback(() => setVersion((v) => v + 1), []);
  return <SummaryContext.Provider value={{ summary, me, ready, refresh }}>{children}</SummaryContext.Provider>;
}

export function useSummary(): SummaryValue {
  return useContext(SummaryContext);
}
