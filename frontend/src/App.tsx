import { Suspense, lazy, useEffect, useState } from "react";
import { BrowserRouter, Link, Route, Routes, useLocation, useNavigate, useParams } from "react-router";
import { Loading } from "./components/LoadState";
import { SummaryProvider, useSummary } from "./components/SummaryContext";
import { Toast } from "./components/Toast";
import { TopBar } from "./components/TopBar";
import { ChapterListPage } from "./pages/ChapterListPage";
import { ChapterPage } from "./pages/ChapterPage";

// 편집기(CodeMirror)가 커서 스테이지 화면은 따로 불러온다
const StagePage = lazy(() => import("./pages/StagePage").then((m) => ({ default: m.StagePage })));

// 주소가 바뀌면 key로 페이지 상태를 새로 만든다
function ChapterRoute() {
  const { chapterId = "" } = useParams();
  return <ChapterPage key={chapterId} chapterId={chapterId} />;
}

function StageRoute() {
  const { stageId = "" } = useParams();
  return (
    <Suspense fallback={<Loading />}>
      <StagePage key={stageId} stageId={stageId} />
    </Suspense>
  );
}

function NotFoundPage() {
  return (
    <main className="page">
      <p>없는 페이지다.</p>
      <Link to="/">챕터 목록으로</Link>
    </main>
  );
}

export const LOGIN_ERROR_MESSAGE = "로그인하지 못했다. 다시 시도한다";
const TOAST_MS = 5000;

/** Google 로그인 실패(?login_error=1)를 알리고 주소에서 지운다(M5).
 * 서버가 전체 페이지 이동으로 보내므로 처음 불러올 때만 본다 */
function LoginErrorToast() {
  const location = useLocation();
  const navigate = useNavigate();
  const [show, setShow] = useState(() => new URLSearchParams(location.search).has("login_error"));

  useEffect(() => {
    if (!show) return;
    const params = new URLSearchParams(location.search);
    if (params.has("login_error")) {
      params.delete("login_error");
      const search = params.toString();
      navigate({ pathname: location.pathname, search: search ? `?${search}` : "" }, { replace: true });
    }
    const timer = setTimeout(() => setShow(false), TOAST_MS);
    return () => clearTimeout(timer);
  }, [show, location.pathname, location.search, navigate]);

  return show ? <Toast message={LOGIN_ERROR_MESSAGE} /> : null;
}

/** 첫 사용자 확인(세션 쿠키)이 끝난 뒤 화면을 띄운다(M5) */
function Pages() {
  const { ready } = useSummary();
  if (!ready) return <Loading />;
  return (
    <Routes>
      <Route path="/" element={<ChapterListPage />} />
      <Route path="/chapters/:chapterId" element={<ChapterRoute />} />
      <Route path="/stages/:stageId" element={<StageRoute />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <SummaryProvider>
        <TopBar />
        <Pages />
        <LoginErrorToast />
      </SummaryProvider>
    </BrowserRouter>
  );
}
