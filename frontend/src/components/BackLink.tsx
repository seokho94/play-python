import type { ReactNode } from "react";
import { Link } from "react-router";
import { Icon } from "./Icon";

/** 위 화면으로 돌아가는 링크(아이콘 + 글자) */
export function BackLink({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Link to={to} className="back-link">
      <Icon name="back" size={14} /> {children}
    </Link>
  );
}
