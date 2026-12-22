export function Stars({ count, max = 3 }: { count: number; max?: number }) {
  return (
    <span className="stars" aria-label={`별 ${count}개`}>
      {"★".repeat(count)}
      <span className="stars-empty">{"☆".repeat(Math.max(0, max - count))}</span>
    </span>
  );
}
