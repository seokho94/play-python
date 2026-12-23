// 인라인 SVG 아이콘(M7 정의서 4절). 글자 옆 장식이므로 기본은 aria-hidden이다
export type IconName =
  | "play"
  | "pause"
  | "reset"
  | "hint"
  | "back"
  | "lock"
  | "check"
  | "x"
  | "restart"
  | "end"
  | "arrow"
  | "star";

/** 별 모양. Stars(여러 개, 빈 별 포함)도 같은 경로를 쓴다 */
export const STAR_PATH = "M12 2.5l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.4l-5.9 3.1 1.2-6.5L2.5 9.4l6.6-.9z";

const PATHS: Record<IconName, string> = {
  play: "M7 5l12 7-12 7z",
  pause: "M7 5h3v14H7zM14 5h3v14h-3z",
  reset: "M4 12a8 8 0 1 0 2.4-5.7M4 4v4h4",
  hint: "M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z",
  back: "M15 5l-7 7 7 7",
  lock: "M7 11V8a5 5 0 0 1 10 0v3M5 11h14v10H5z",
  check: "M5 12.5l4.5 4.5L19 7",
  x: "M6 6l12 12M18 6L6 18",
  restart: "M6 5v14M19 5L9 12l10 7z",
  end: "M18 5v14M5 5l10 7-10 7z",
  arrow: "M5 12h14M13 6l6 6-6 6",
  star: STAR_PATH,
};

const FILLED = new Set<IconName>(["play", "pause", "restart", "end", "star"]);

interface Props {
  name: IconName;
  size?: number;
  label?: string;
  /** 색 등 추가 클래스(예: "icon-gold") */
  className?: string;
}

export function Icon({ name, size = 16, label, className }: Props) {
  const filled = FILLED.has(name);
  return (
    <svg
      className={className ? `icon ${className}` : "icon"}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill={filled ? "currentColor" : "none"}
      stroke={filled ? "none" : "currentColor"}
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden={label ? undefined : true}
      aria-label={label}
      role={label ? "img" : undefined}
    >
      <path d={PATHS[name]} />
    </svg>
  );
}
