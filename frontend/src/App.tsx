import { Suspense, lazy, useCallback, useEffect, useState } from "react";
import { BrowserRouter, Link, Route, Routes, useLocation, useNavigate, useParams } from "react-router";
import { Loading } from "./components/LoadState";
import { SummaryProvider, useSummary } from "./components/SummaryContext";
import { Toast } from "./components/Toast";
import { TopBar } from "./components/TopBar";
import { ChapterListPage } from "./pages/ChapterListPage";
import { ChapterPage } from "./pages/ChapterPage";
import { DungeonPage } from "./pages/DungeonPage";
import { FloorPage } from "./pages/FloorPage";
import { paths, routePatterns } from "./lib/paths";

// 편집기(CodeMirror)가 커서 스테이지 화면은 따로 불러온다
const loadStagePage = () => import("./pages/StagePage");
const StagePage = lazy(() => loadStagePage().then((m) => ({ default: m.StagePage })));
// 수업 화면(M21)도 편집기를 쓴다
const LessonPage = lazy(() => import("./pages/LessonPage").then((m) => ({ default: m.LessonPage })));

/** 브라우저가 한가할 때 부른다. requestIdleCallback이 없으면(Safari) 다음 틱에 */
function whenIdle(callback: () => void): () => void {
  if (typeof window.requestIdleCallback === "function") {
    const id = window.requestIdleCallback(callback);
    return () => window.cancelIdleCallback(id);
  }
  const timer = setTimeout(callback, 1);
  return () => clearTimeout(timer);
}

// 주소가 바뀌면 key로 페이지 상태를 새로 만든다
function ChapterRoute() {
  const { chapterId = "" } = useParams();
  return <ChapterPage key={chapterId} chapterId={chapterId} />;
}

function LessonRoute() {
  const { chapterId = "" } = useParams();
  return (
    <Suspense fallback={<Loading />}>
      <LessonPage key={chapterId} chapterId={chapterId} />
    </Suspense>
  );
}

function FloorRoute() {
  const { floorId = "" } = useParams();
  return <FloorPage key={floorId} floorId={floorId} />;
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
      <Link to={paths.home}>챕터 목록으로</Link>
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
  }, [show, location.pathname, location.search, navigate]);

  const hide = useCallback(() => setShow(false), []);
  return show ? <Toast message={LOGIN_ERROR_MESSAGE} durationMs={TOAST_MS} onClose={hide} /> : null;
}

/** 첫 사용자 확인(세션 쿠키)이 끝난 뒤 화면을 띄운다(M5) */
function Pages() {
  const { ready } = useSummary();
  // 스테이지 화면 코드(편집기 포함)를 미리 받아 스테이지로 들어갈 때 기다림을 한 번으로 줄인다(M13)
  useEffect(() => {
    if (!ready) return;
    return whenIdle(() => void loadStagePage());
  }, [ready]);
  if (!ready) return <Loading />;
  return (
    <Routes>
      <Route path={routePatterns.home} element={<ChapterListPage />} />
      <Route path={routePatterns.chapter} element={<ChapterRoute />} />
      <Route path={routePatterns.lesson} element={<LessonRoute />} />
      <Route path={routePatterns.stage} element={<StageRoute />} />
      <Route path={routePatterns.dungeon} element={<DungeonPage />} />
      <Route path={routePatterns.floor} element={<FloorRoute />} />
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
