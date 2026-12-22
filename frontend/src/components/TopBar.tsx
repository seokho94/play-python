import { Link } from "react-router";
import { Stars } from "./Stars";
import { useSummary } from "./SummaryContext";

export function TopBar() {
  const { summary } = useSummary();
  return (
    <header className="topbar">
      <Link to="/" className="brand" aria-label="play-python 처음으로">
        play<span className="dot">·</span>python
      </Link>
      {summary && (
        <span className="topbar-user">
          {summary.displayName}
          <span className="topbar-stars" aria-label={`별 합계 ${summary.totalStars}`}>
            <Stars count={1} max={1} size={15} /> {summary.totalStars}
          </span>
        </span>
      )}
    </header>
  );
}
