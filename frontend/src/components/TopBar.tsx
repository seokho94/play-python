import { Link } from "react-router";
import { useSummary } from "./SummaryContext";

export function TopBar() {
  const { summary } = useSummary();
  return (
    <header className="topbar">
      <Link to="/" className="brand">
        play-python
      </Link>
      {summary && (
        <span className="topbar-user">
          {summary.displayName} <span className="stars">★ {summary.totalStars}</span>
        </span>
      )}
    </header>
  );
}
