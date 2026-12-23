import type { ReactNode } from "react";

/** 카드 제목(금색 작은 글자). 스테이지 화면 왼쪽 카드들이 쓴다 */
export function CardTitle({ children }: { children: ReactNode }) {
  return <h3 className="card-title">{children}</h3>;
}

/** 스테이지 화면 왼쪽 정보 카드. title을 주면 카드 제목을 그린다 */
export function InfoCard({ title, children }: { title?: ReactNode; children: ReactNode }) {
  return (
    <section className="card info-card">
      {title !== undefined && <CardTitle>{title}</CardTitle>}
      {children}
    </section>
  );
}
