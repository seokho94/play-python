import type { ReactNode } from "react";

/** 왼쪽 굵은 선 안내 상자(M18). danger: 오류, gold: 안내 */
export function Callout({
  tone,
  role,
  className,
  children,
}: {
  tone: "danger" | "gold";
  role?: "alert";
  className?: string;
  children: ReactNode;
}) {
  return (
    <div className={["callout", tone, className].filter(Boolean).join(" ")} role={role}>
      {children}
    </div>
  );
}
