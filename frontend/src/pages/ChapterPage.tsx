import { useState } from "react";
import { api } from "../api/client";
import type { StageSummary } from "../api/types";
import { BackLink } from "../components/BackLink";
import { ButtonLink } from "../components/Button";
import { CardTitle } from "../components/InfoCard";
import { Icon } from "../components/Icon";
import { Loading, PageError } from "../components/LoadState";
import { Markdown } from "../components/Markdown";
import { StagePath, StageSummaryCard, type StageNode } from "../components/StagePath";
import { Stars } from "../components/Stars";
import { paths } from "../lib/paths";
import { firstOpen } from "../lib/stage";
import { useApi } from "../lib/useApi";

const STATE_LABEL = { locked: "잠김", open: "열림", cleared: "완료" } as const;
const BACK = { to: paths.home, label: "챕터 목록" };

function stageNode(stage: StageSummary, index: number): StageNode {
  return {
    id: stage.id,
    no: index + 1,
    name: stage.title,
    state: stage.state,
    status:
      stage.state === "cleared" ? (
        <Stars count={stage.best_stars} size={14} />
      ) : (
        <>
          {stage.state === "locked" && <Icon name="lock" size={12} />}
          {STATE_LABEL[stage.state]}
        </>
      ),
  };
}

function summaryStatus(stage: StageSummary) {
  if (stage.state === "cleared")
    return (
      <>
        최고 <Stars count={stage.best_stars} size={15} />
      </>
    );
  if (stage.state === "open") return "아직 풀지 않았다";
  return (
    <>
      <Icon name="lock" size={14} /> 앞 스테이지를 완료하면 열린다
    </>
  );
}

/** 수업 카드(M21): 챕터 스테이지를 하나도 깨지 않았으면 "수업 보기"가 주 버튼이다 */
function LessonCard({ chapterId, topics, fresh }: { chapterId: string; topics: number; fresh: boolean }) {
  return (
    <section className="card lesson-card">
      <div>
        <CardTitle>수업</CardTitle>
        <p className="muted">주제 {topics}개 · 이 챕터에서 쓰는 개념을 예제로 먼저 본다</p>
      </div>
      <ButtonLink variant={fresh ? "primary" : "secondary"} iconEnd="arrow" to={paths.lesson(chapterId)}>
        수업 보기
      </ButtonLink>
    </section>
  );
}

/** S02 챕터 */
export function ChapterPage({ chapterId }: { chapterId: string }) {
  const { data, error, reload } = useApi(() => api.chapter(chapterId), [chapterId]);
  // 고르기 전에는 첫 열린 스테이지(firstOpen)를 보여준다
  const [picked, setPicked] = useState<string | null>(null);

  if (error) return <PageError message={error} onRetry={reload} back={BACK} />;
  if (!data) return <Loading />;

  const selected = picked ?? firstOpen(data.stages);
  const index = data.stages.findIndex((s) => s.id === selected);
  const stage = index >= 0 ? data.stages[index] : null;
  return (
    <main className="page">
      <div className="page-head">
        <BackLink to={BACK.to}>{BACK.label}</BackLink>
        <h1>
          {data.position}장 {data.title}
        </h1>
      </div>
      <div className="chapter-intro">
        <Markdown text={data.intro} />
      </div>
      {data.lesson_topics > 0 && (
        <LessonCard
          chapterId={data.id}
          topics={data.lesson_topics}
          fresh={data.stages.every((s) => s.state !== "cleared")}
        />
      )}
      <StagePath nodes={data.stages.map(stageNode)} selected={selected} onSelect={setPicked} />
      {stage && (
        <StageSummaryCard
          title={`${index + 1}. ${stage.title}`}
          type={stage.type}
          goal={<Markdown text={stage.goal} />}
          status={summaryStatus(stage)}
          to={stage.state === "locked" ? null : paths.stage(stage.id)}
          actionLabel={stage.state === "cleared" ? "다시 하기" : "시작"}
        />
      )}
    </main>
  );
}
