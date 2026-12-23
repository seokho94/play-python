"""영역(M15): 학교 챕터와 던전 층. DB·API 값은 문자열 그대로다."""

from enum import StrEnum


class Area(StrEnum):
    SCHOOL = "school"
    DUNGEON = "dungeon"
