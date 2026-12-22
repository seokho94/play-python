import { Suspense, lazy } from "react";
import { BrowserRouter, Link, Route, Routes, useParams } from "react-router";
import { Loading } from "./components/LoadState";
import { SummaryProvider } from "./components/SummaryContext";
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

export function App() {
  return (
    <BrowserRouter>
      <SummaryProvider>
        <TopBar />
        <Routes>
          <Route path="/" element={<ChapterListPage />} />
          <Route path="/chapters/:chapterId" element={<ChapterRoute />} />
          <Route path="/stages/:stageId" element={<StageRoute />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </SummaryProvider>
    </BrowserRouter>
  );
}
