import type { ReactNode } from "react";
import { Link } from "react-router";

/** 진행 막대. total이 0이면 비어 있다 */
export function ProgressBar({ value, total }: { value: number; total: number }) {
  const percent = total ? (value / total) * 100 : 0;
  return (
    <div className="progress" aria-hidden="true">
      <span style={{ width: `${percent}%` }} />
    </div>
  );
}

interface Props {
  /** 있으면 링크 카드, 없으면 잠긴 카드 */
  to?: string;
  /** 카드 모양 추가 클래스(예: "floor-card") */
  className?: string;
  /** 왼쪽 위 번호(예: "1장", "2층") */
  label: ReactNode;
  /** 오른쪽 위 꼬리표 */
  badge?: ReactNode;
  title: ReactNode;
  value: number;
  total: number;
  /** 아래 줄 왼쪽·오른쪽 */
  meta: [ReactNode, ReactNode];
}

/** 챕터 목록·던전 지도의 진행 카드(M18) */
export function ProgressCard({ to, className, label, badge, title, value, total, meta }: Props) {
  const body = (
    <>
      <div className="chapter-no">
        <span>{label}</span>
        {badge}
      </div>
      <div className="chapter-title">{title}</div>
      <ProgressBar value={value} total={total} />
      <div className="chapter-meta">
        <span>{meta[0]}</span>
        <span>{meta[1]}</span>
      </div>
    </>
  );
  const classes = ["card", "chapter-card", className];
  if (to === undefined) {
    return (
      <div className={[...classes, "locked"].filter(Boolean).join(" ")} aria-disabled="true">
        {body}
      </div>
    );
  }
  return (
    <Link className={classes.filter(Boolean).join(" ")} to={to}>
      {body}
    </Link>
  );
}
