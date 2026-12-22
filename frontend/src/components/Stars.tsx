const STAR = "M12 2.5l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.4l-5.9 3.1 1.2-6.5L2.5 9.4l6.6-.9z";

/** 받은 별은 금색, 못 받은 별은 테두리만. animate면 하나씩 나타난다(성공 창) */
export function Stars({
  count,
  max = 3,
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
          <path d={STAR} />
        </svg>
      ))}
    </span>
  );
}
