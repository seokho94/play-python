import { MAX_STARS } from "../lib/stars";
import { STAR_PATH } from "./Icon";

/** 받은 별은 금색, 못 받은 별은 테두리만. animate면 하나씩 나타난다(성공 창) */
export function Stars({
  count,
  max = MAX_STARS,
  size = 16,
  animate = false,
}: {
  count: number;
  max?: number;
  size?: number;
  animate?: boolean;
}) {
  return (
    <span className={animate ? "stars animate" : "stars"} role="img" aria-label={`별 ${count}개`}>
      {Array.from({ length: max }, (_, i) => (
        <svg
          key={i}
          width={size}
          height={size}
          viewBox="0 0 24 24"
          className={i < count ? "star on" : "star off"}
          style={animate ? { animationDelay: `${i * 0.15}s` } : undefined}
          aria-hidden="true"
        >
          <path d={STAR_PATH} />
        </svg>
      ))}
    </span>
  );
}
