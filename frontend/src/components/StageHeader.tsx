import type { StageDetail } from "../api/types";
import { RECORD_LABEL, roomRecord } from "../lib/dungeon";
import { paths } from "../lib/paths";
import { BackLink } from "./BackLink";
import { BossBadge } from "./Badge";
import { Stars } from "./Stars";

/** 스테이지 화면 머리말: 돌아가기, 제목, 최고 기록. 학교·던전·예측 화면이 같이 쓴다(M20) */
export function StageHeader({ stage, bestStars }: { stage: StageDetail; bestStars: number }) {
  const dungeon = stage.area === "dungeon";
  const record = roomRecord(false, bestStars);
  return (
    <div className="stage-head">
      {dungeon ? (
        <BackLink to={paths.floor(stage.chapter_id)}>
          던전 {stage.chapter_position}층 {stage.chapter_title}
        </BackLink>
      ) : (
        <BackLink to={paths.chapter(stage.chapter_id)}>
          {stage.chapter_position}장 {stage.chapter_title}
        </BackLink>
      )}
      <h1>
        {dungeon ? stage.title : `${stage.chapter_position}-${stage.stage_position} ${stage.title}`}
        {stage.is_boss && <BossBadge />}
      </h1>
      {dungeon ? (
        <span className="best">
          기록 <span className={`record ${record}`}>{RECORD_LABEL[record]}</span>
        </span>
      ) : (
        <span className="best">
          최고 <Stars count={bestStars} />
        </span>
      )}
    </div>
  );
}
