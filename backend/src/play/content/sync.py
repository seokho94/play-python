"""스테이지 파일 → DB 동기화(FR-STG-03, M2 정의서 5.2절)."""

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from play.content.errors import load_error_guides
from play.content.loader import load_content
from play.content.misconceptions import load_misconceptions
from play.db import utcnow
from play.models import Chapter, Stage


@dataclass
class SyncReport:
    added: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    deactivated: list[str] = field(default_factory=list)
    unchanged: int = 0

    def summary(self) -> str:
        return (
            f"추가 {len(self.added)}, 변경 {len(self.updated)}, "
            f"비활성 {len(self.deactivated)}, 그대로 {self.unchanged}"
        )


def content_version(data: dict) -> str:
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def sync_content(session: Session, content_dir: Path) -> SyncReport:
    """오류가 있으면 ContentError를 던지고 DB는 바꾸지 않는다."""
    chapters = load_content(content_dir)
    load_error_guides(content_dir / "errors.yaml")
    load_misconceptions(content_dir / "misconceptions.yaml")

    report = SyncReport()
    existing_chapters = {c.id: c for c in session.scalars(select(Chapter))}
    existing_stages = {s.id: s for s in session.scalars(select(Stage))}
    seen_chapters: set[str] = set()
    seen_stages: set[str] = set()

    for chapter_pos, loaded_chapter in enumerate(chapters):
        # None 필드를 빼야 수업이 없는 챕터의 버전 해시가 M21 전과 같다
        data = loaded_chapter.chapter.model_dump(mode="json", exclude_none=True)
        version = content_version(data)
        seen_chapters.add(loaded_chapter.id)
        row = existing_chapters.get(loaded_chapter.id)
        area = loaded_chapter.area
        if row is None:
            session.add(
                Chapter(
                    id=loaded_chapter.id,
                    position=chapter_pos,
                    data=data,
                    version=version,
                    active=True,
                    area=area,
                )
            )
            report.added.append(loaded_chapter.id)
        elif (row.version, row.position, row.active, row.area) != (
            version,
            chapter_pos,
            True,
            area,
        ):
            row.data, row.version, row.position, row.active = data, version, chapter_pos, True
            row.area = area
            report.updated.append(loaded_chapter.id)
        else:
            report.unchanged += 1
        # 스테이지가 챕터를 참조하므로 챕터를 먼저 쓴다
        session.flush()

        for stage_pos, loaded_stage in enumerate(loaded_chapter.stages):
            stage_data = loaded_stage.stage.model_dump(mode="json")
            stage_version = content_version(stage_data)
            seen_stages.add(loaded_stage.id)
            current = existing_stages.get(loaded_stage.id)
            state = (loaded_chapter.id, stage_pos, stage_version, True)
            if current is None:
                session.add(
                    Stage(
                        id=loaded_stage.id,
                        chapter_id=loaded_chapter.id,
                        position=stage_pos,
                        type=loaded_stage.stage.type,
                        data=stage_data,
                        version=stage_version,
                        active=True,
                        updated_at=utcnow(),
                    )
                )
                report.added.append(loaded_stage.id)
            elif (current.chapter_id, current.position, current.version, current.active) != state:
                current.chapter_id = loaded_chapter.id
                current.position = stage_pos
                current.type = loaded_stage.stage.type
                current.data = stage_data
                current.version = stage_version
                current.active = True
                current.updated_at = utcnow()
                report.updated.append(loaded_stage.id)
            else:
                report.unchanged += 1

    for stage_id, row in existing_stages.items():
        if stage_id not in seen_stages and row.active:
            row.active = False
            report.deactivated.append(stage_id)
    for chapter_id, row in existing_chapters.items():
        if chapter_id not in seen_chapters and row.active:
            row.active = False
            report.deactivated.append(chapter_id)

    session.commit()
    return report
