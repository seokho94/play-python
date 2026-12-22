import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api } from "../api/client";

interface Summary {
  displayName: string;
  totalStars: number;
}

interface SummaryValue {
  summary: Summary | null;
  refresh: () => void;
}

const SummaryContext = createContext<SummaryValue>({ summary: null, refresh: () => {} });

/** 상단 바의 사용자 이름·별점 합계. 제출 성공 뒤 refresh로 다시 읽는다. */
export function SummaryProvider({ children }: { children: ReactNode }) {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [version, setVersion] = useState(0);

  useEffect(() => {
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
  }, [version]);

  const refresh = useCallback(() => setVersion((v) => v + 1), []);
  return <SummaryContext.Provider value={{ summary, refresh }}>{children}</SummaryContext.Provider>;
}

export function useSummary(): SummaryValue {
  return useContext(SummaryContext);
}
