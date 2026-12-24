import { useCallback, useState } from "react";
import { api, errorMessage } from "../api/client";
import type { LessonSection, RunResult } from "../api/types";
import { BackLink } from "../components/BackLink";
import { Button, ButtonLink } from "../components/Button";
import { CodeEditor } from "../components/CodeEditor";
import { InfoCard } from "../components/InfoCard";
import { Loading, PageError } from "../components/LoadState";
import { Markdown } from "../components/Markdown";
import { ErrorDetail } from "../components/ResultPanel";
import { paths } from "../lib/paths";
import { hasError } from "../lib/result";
import { useApi } from "../lib/useApi";

export const LESSON_TITLE = "수업";
const NOTHING = "(출력 없음)";

/**
 * S10 수업(M21, FR-LRN-07). 챕터 개념을 주제별로 설명하고 예제를 고쳐 실행해 보게 한다.
 * 판정·기록이 없고 잠금에 영향을 주지 않는다.
 */
export function LessonPage({ chapterId }: { chapterId: string }) {
  const { data, error, reload } = useApi(() => api.lesson(chapterId), [chapterId]);
  const back = { to: paths.chapter(chapterId), label: "챕터로" };
  if (error) return <PageError message={error} onRetry={reload} back={back} />;
  if (!data) return <Loading />;
  return (
    <main className="page lesson-page">
      <div className="page-head">
        <BackLink to={back.to}>
          {data.chapter_position}장 {data.chapter_title}
        </BackLink>
        <h1>{LESSON_TITLE}</h1>
      </div>
      <ol className="lesson-sections">
        {data.sections.map((section, i) => (
          <li key={i}>
            <LessonTopic chapterId={chapterId} no={i + 1} section={section} />
          </li>
        ))}
      </ol>
      <div className="lesson-actions">
        <ButtonLink to={back.to}>챕터로</ButtonLink>
        <ButtonLink variant="primary" size="lg" iconEnd="arrow" to={paths.stage(data.first_stage_id)}>
          첫 스테이지로
        </ButtonLink>
      </div>
    </main>
  );
}

function LessonTopic({ chapterId, no, section }: { chapterId: string; no: number; section: LessonSection }) {
  return (
    <InfoCard title={`${no}. ${section.title}`}>
      <Markdown text={section.body} />
      {section.example !== null && <LessonExample chapterId={chapterId} example={section.example} />}
    </InfoCard>
  );
}

/** 고쳐서 실행해 볼 수 있는 예제. 실행 결과는 이 예제 아래에만 보인다 */
function LessonExample({ chapterId, example: raw }: { chapterId: string; example: string }) {
  // YAML 블록 끝 줄바꿈 때문에 편집기에 빈 줄이 하나 더 보이지 않게 한다
  const example = raw.replace(/\n+$/, "");
  const [code, setCode] = useState(example);
  const [result, setResult] = useState<RunResult | null>(null);
  // 실행할 때마다 늘려 편집기 에러 줄을 다시 표시한다
  const [runs, setRuns] = useState(0);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = useCallback(async () => {
    if (running) return;
    setRunning(true);
    setError(null);
    try {
      setResult(await api.lessonRun(chapterId, code));
      setRuns((n) => n + 1);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setRunning(false);
    }
  }, [chapterId, code, running]);

  const reset = () => {
    setCode(example);
    setResult(null);
  };

  return (
    <div className="lesson-example">
      <div className="lesson-example-bar">
        <span className="lesson-example-label">예제</span>
        <Button size="sm" icon="play" kbd="Ctrl+Enter" onClick={() => void run()} disabled={running}>
          {running ? "실행 중" : "실행"}
        </Button>
        <Button size="sm" icon="reset" onClick={reset} disabled={code === example && result === null}>
          처음 코드로
        </Button>
        {error && <span className="run-error">{error}</span>}
      </div>
      <CodeEditor
        value={code}
        onChange={setCode}
        onRun={() => void run()}
        onSubmit={() => {}}
        errorLine={result && hasError(result) ? (result.error?.line ?? null) : null}
        errorKey={runs}
      />
      {result &&
        (hasError(result) ? (
          <ErrorDetail result={result} />
        ) : (
          <pre className="output" aria-label="실행 결과">
            {result.stdout || NOTHING}
          </pre>
        ))}
    </div>
  );
}
