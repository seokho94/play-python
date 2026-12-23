"""진행 규칙(FR-PRG-01~03, M2 정의서 5.5절). 잠김 상태는 저장하지 않고 계산한다."""

from dataclasses import dataclass
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from play.areas import Area
from play.db import utcnow
from play.judge.stars import MAX_STARS
from play.models import Chapter, Progress, Stage

StageState = Literal["locked", "open", "cleared"]


@dataclass
class FloorRecord:
    """던전 층 기록(M15 정의서 4절)."""

    rooms_total: int
    rooms_cleared: int
    rooms_perfect: int
    boss_defeated: bool

    @property
    def conquered(self) -> bool:
        return self.rooms_total > 0 and self.rooms_perfect == self.rooms_total


@dataclass
class Course:
    """활성 스테이지의 전체 순서와 한 사용자의 진행. 학교·던전 영역을 따로 계산한다(M15)."""

    chapters: list[Chapter]
    stages: list[Stage]
    progress: dict[str, Progress]

    @property
    def stage_ids(self) -> list[str]:
        return [s.id for s in self.stages]

    # ---- 영역 ----

    def chapter(self, chapter_id: str) -> Chapter | None:
        return next((c for c in self.chapters if c.id == chapter_id), None)

    def stage(self, stage_id: str) -> Stage | None:
        return next((s for s in self.stages if s.id == stage_id), None)

    def chapter_of(self, stage: Stage) -> Chapter:
        chapter = self.chapter(stage.chapter_id)
        assert chapter is not None  # load_course가 활성 챕터의 스테이지만 싣는다
        return chapter

    def area_of(self, chapter_id: str) -> Area:
        chapter = self.chapter(chapter_id)
        return Area(chapter.area) if chapter else Area.SCHOOL

    def position(self, chapter: Chapter) -> int:
        """영역 안 순서(1부터): 학교 n장, 던전 n층."""
        group = self.floors if chapter.area == Area.DUNGEON else self.school_chapters
        return group.index(chapter) + 1

    @property
    def school_chapters(self) -> list[Chapter]:
        return [c for c in self.chapters if c.area == Area.SCHOOL]

    @property
    def floors(self) -> list[Chapter]:
        return [c for c in self.chapters if c.area == Area.DUNGEON]

    @property
    def school_stages(self) -> list[Stage]:
        school = {c.id for c in self.school_chapters}
        return [s for s in self.stages if s.chapter_id in school]

    def boss_id(self, floor: Chapter) -> str:
        return f"{floor.id}-{floor.data['boss']}"

    def is_boss(self, stage_id: str) -> bool:
        return any(self.boss_id(f) == stage_id for f in self.floors)

    # ---- 진행 ----

    def cleared(self, stage_id: str) -> bool:
        p = self.progress.get(stage_id)
        return bool(p and p.cleared)

    def best_stars(self, stage_id: str) -> int:
        p = self.progress.get(stage_id)
        return p.best_stars if p else 0

    def perfect(self, stage_id: str) -> bool:
        """던전 방 완벽 클리어: 보너스 조건이 없으므로 별 3 = 힌트 없이 통과."""
        return self.cleared(stage_id) and self.best_stars(stage_id) == MAX_STARS

    def state(self, stage_id: str, opened: dict[str, bool] | None = None) -> StageState:
        """챕터·층 화면의 스테이지 상태. 여러 번 부를 때는 open_map()을 넘긴다."""
        if self.cleared(stage_id):
            return "cleared"
        opened = self.open_map() if opened is None else opened
        return "open" if opened.get(stage_id, False) else "locked"

    def is_open(self, stage_id: str) -> bool:
        return self.open_map().get(stage_id, False)

    def open_map(self) -> dict[str, bool]:
        school_ids = [s.id for s in self.school_stages]
        result = compute_open(school_ids, {s for s in school_ids if self.cleared(s)})
        for floor in self.floors:
            rooms = self.chapter_stages(floor.id)
            boss = self.boss_id(floor)
            normal_done = all(self.cleared(r.id) for r in rooms if r.id != boss)
            for room in rooms:
                if room.id == boss:
                    result[room.id] = normal_done or self.cleared(room.id)
                else:
                    result[room.id] = True
        return result

    def chapter_stages(self, chapter_id: str) -> list[Stage]:
        return [s for s in self.stages if s.chapter_id == chapter_id]

    def floor_record(self, floor: Chapter) -> FloorRecord:
        rooms = self.chapter_stages(floor.id)
        return FloorRecord(
            rooms_total=len(rooms),
            rooms_cleared=sum(1 for r in rooms if self.cleared(r.id)),
            rooms_perfect=sum(1 for r in rooms if self.perfect(r.id)),
            boss_defeated=self.cleared(self.boss_id(floor)),
        )

    def continue_stage_id(self) -> str | None:
        """이어서 하기: 학교만(던전은 자유 순서라 이어서 할 곳이 없다)."""
        opened = self.open_map()
        for stage in self.school_stages:
            if opened[stage.id] and not self.cleared(stage.id):
                return stage.id
        return None

    def next_stage_id(self, stage_id: str) -> str | None:
        stage = next(s for s in self.stages if s.id == stage_id)
        if self.area_of(stage.chapter_id) == Area.SCHOOL:
            ids = [s.id for s in self.school_stages]
            index = ids.index(stage_id)
            return ids[index + 1] if index + 1 < len(ids) else None
        # 던전: 같은 층에서 지금 방 다음부터 돌며 미클리어 일반 방, 없으면 열린 보스 방
        floor = self.chapter_of(stage)
        boss = self.boss_id(floor)
        rooms = [r.id for r in self.chapter_stages(floor.id)]
        index = rooms.index(stage_id)
        for room_id in rooms[index + 1 :] + rooms[: index + 1]:
            if room_id not in (stage_id, boss) and not self.cleared(room_id):
                return room_id
        if boss != stage_id and self.is_open(boss) and not self.cleared(boss):
            return boss
        return None

    def next_new_chapter(self, stage_id: str) -> bool:
        """다음 스테이지가 다른 챕터에 있는가(M18). 화면이 스테이지 ID 모양을 보지 않게 한다."""
        next_id = self.next_stage_id(stage_id)
        if next_id is None:
            return False
        current, following = self.stage(stage_id), self.stage(next_id)
        return bool(current and following and current.chapter_id != following.chapter_id)


def compute_open(stage_ids: list[str], cleared: set[str]) -> dict[str, bool]:
    """열림: 완료했거나, 전체 첫 스테이지이거나, 바로 앞 스테이지를 완료했다."""
    result = {}
    for i, stage_id in enumerate(stage_ids):
        result[stage_id] = stage_id in cleared or i == 0 or stage_ids[i - 1] in cleared
    return result


def load_course(session: Session, user_id: int) -> Course:
    chapters = list(
        session.scalars(select(Chapter).where(Chapter.active).order_by(Chapter.position))
    )
    chapter_order = {c.id: c.position for c in chapters}
    stages = sorted(
        (
            s
            for s in session.scalars(select(Stage).where(Stage.active))
            if s.chapter_id in chapter_order
        ),
        key=lambda s: (chapter_order[s.chapter_id], s.position),
    )
    progress = {
        p.stage_id: p for p in session.scalars(select(Progress).where(Progress.user_id == user_id))
    }
    return Course(chapters, stages, progress)


def apply_result(progress: Progress, passed: bool, stars: int) -> None:
    """통과하면 완료·최고 별점 갱신. 실패는 최고 별점을 바꾸지 않는다."""
    if not passed:
        return
    if not progress.cleared:
        progress.cleared = True
        progress.cleared_at = utcnow()
    progress.best_stars = max(progress.best_stars or 0, stars)
