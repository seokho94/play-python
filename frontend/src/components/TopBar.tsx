import { Link, useLocation } from "react-router";
import { api, googleLoginUrl } from "../api/client";
import { paths } from "../lib/paths";
import { Button, ButtonAnchor } from "./Button";
import { Icon } from "./Icon";
import { useSummary } from "./SummaryContext";

export function TopBar() {
  const { summary, me } = useSummary();
  const location = useLocation();
  const member = me?.user.kind === "member";
  const canLogin = !member && me?.login.google === true;

  const logout = () => {
    // 세션이 바뀌므로 화면 상태를 모두 새로 읽는다
    api
      .logout()
      .catch(() => undefined)
      .finally(() => window.location.assign(paths.home));
  };

  return (
    <header className="topbar">
      <Link to={paths.home} className="brand" aria-label="play-python 처음으로">
        play<span className="dot">·</span>python
      </Link>
      <span className="topbar-user">
        {summary && (
          <>
            {member ? me.user.display_name : summary.displayName}
            <span className="topbar-stars" aria-label={`별 합계 ${summary.totalStars}`}>
              <Icon name="star" size={15} /> {summary.totalStars}
            </span>
          </>
        )}
        {canLogin && (
          <ButtonAnchor size="sm" variant="primary" href={googleLoginUrl(location.pathname + location.search)}>
            Google로 로그인
          </ButtonAnchor>
        )}
        {member && (
          <Button size="sm" variant="ghost" onClick={logout}>
            로그아웃
          </Button>
        )}
      </span>
    </header>
  );
}
