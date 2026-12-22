---
paths:
  - "**/*.py"
  - "**/pyproject.toml"
  - "**/requirements*.txt"
  - "**/uv.lock"
  - "**/setup.py"
---

<!-- set-claude Python 프로필이 관리하는 파일이다. 고치면 다음 설치 때 갱신되지 않는다. 프로젝트 고유 규칙은 CLAUDE.md에 적는다. -->

# Python 규칙 (set-claude)

- 패키지 도구는 저장소에 있는 잠금 파일을 따른다. `uv.lock`이면 uv(`uv sync`, `uv run …`, 의존성 추가는 `uv add`), `poetry.lock`이면 poetry, `requirements.txt`만 있으면 `.venv` 가상환경과 pip. 섞어 쓰지 않는다.
- 전역 Python에 패키지를 설치하지 않는다. 실행과 테스트는 가상환경 안에서 한다(`uv run pytest`, `uv run python -m …`).
- 잠금 파일은 손으로 고치지 않는다.
- 작업을 마치기 전에 프로젝트에 설정된 테스트와 린트(예: pytest, ruff)를 돌린다. 설정에 없는 도구를 새로 들이지 않는다.
- Windows에서 한글 출력이 깨지면 `PYTHONIOENCODING=utf-8`을 붙인다. `uv`가 PATH에 없으면 `py -m uv`를 쓴다.
