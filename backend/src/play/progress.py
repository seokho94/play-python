"""진행 규칙(FR-PRG-01~03, M2 정의서 5.5절). 잠김 상태는 저장하지 않고 계산한다."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from play.db import utcnow
from play.models import Chapter, Progress, Stage


@dataclass
class Course:
    """활성 스테이지의 전체 순서와 한 사용자의 진행."""

    chapters: list[Chapter]
    stages: list[Stage]
    progress: dict[str, Progress]

    @property
    def stage_ids(self) -> list[str]:
        return [s.id for s in self.stages]

    def cleared(self, stage_id: str) -> bool:
        p = self.progress.get(stage_id)
        return bool(p and p.cleared)

    def best_stars(self, stage_id: str) -> int:
        p = self.progress.get(stage_id)
        return p.best_stars if p else 0

    def is_open(self, stage_id: str) -> bool:
        return compute_open(self.stage_ids, {s for s in self.stage_ids if self.cleared(s)})[
            stage_id
        ]

    def open_map(self) -> dict[str, bool]:
        return compute_open(self.stage_ids, {s for s in self.stage_ids if self.cleared(s)})

    def chapter_stages(self, chapter_id: str) -> list[Stage]:
        return [s for s in self.stages if s.chapter_id == chapter_id]

    def continue_stage_id(self) -> str | None:
        opened = self.open_map()
        for stage_id in self.stage_ids:
            if opened[stage_id] and not self.cleared(stage_id):
                return stage_id
        return None

    def next_stage_id(self, stage_id: str) -> str | None:
        ids = self.stage_ids
        index = ids.index(stage_id)
        return ids[index + 1] if index + 1 < len(ids) else None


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
