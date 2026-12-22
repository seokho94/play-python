# play-python

코드 블록에 Python 코드를 작성해 실행하고, 판정을 통과하며 스테이지를 푸는 학습 게임이다. 세계관은 "마법 학교"다.

- 챕터 12개, 스테이지 120개: 출력, 변수·자료형, 연산자, 문자열, 조건문, 반복문, 리스트·튜플, 딕셔너리·집합, 함수, 예외와 디버깅, 모듈, 클래스
- 문제 풀이형(출력·함수·변수 판정)과 캐릭터 조작형(격자 맵 위 견습 마법사를 `move()` 등으로 움직임)
- 현재 단계: 로컬 개발용. 진행은 로컬 게스트 1명으로 SQLite에 저장한다. 계정·공개 배포는 아직 없다

## 1. 준비물

| 도구 | 버전 | 확인 명령 |
| --- | --- | --- |
| Python | 3.14 | `py -3.14 --version` |
| uv | 0.11 이상 | `uv --version` (PATH에 없으면 `py -m uv`) |
| Node.js | 24.18.0 | `node --version` (nvm-windows: `nvm use 24.18.0`) |

Docker는 필요 없다. 개발 단계는 로컬 프로세스로 코드를 실행한다.

## 2. 설치

```bash
# 서버
cd backend
uv sync

# 화면
cd ../frontend
npm install
```

## 3. 실행

터미널 두 개를 연다. API 서버를 먼저 띄운다.

```bash
# 터미널 1: API 서버(127.0.0.1:8000)
cd backend
uv run play serve
```

처음 실행하면 DB(`var/play.db`)를 만들고 `content/`의 스테이지를 DB에 넣은 뒤 서버를 연다. 다음 줄이 보이면 준비된 것이다.

```
동기화: 추가 66, 변경 0, 비활성 0, 그대로 0
INFO:     Uvicorn running on http://127.0.0.1:8000
```

```bash
# 터미널 2: 화면(127.0.0.1:5173)
cd frontend
npm run dev
```

브라우저에서 <http://127.0.0.1:5173> 을 연다. 화면 폭 1280px 이상 데스크톱 브라우저(Chrome, Edge, Firefox) 기준이다.

멈출 때는 각 터미널에서 `Ctrl+C`를 누른다.

### 처음부터 다시 플레이하기

진행 기록은 `var/play.db`에 있다. 두 서버를 멈추고 저장소 맨 위 폴더에서 아래 파일을 지운 뒤 `uv run play serve`를 다시 실행한다.

```bash
# Git Bash
rm -f var/play.db var/play.db-wal var/play.db-shm
```

```powershell
# PowerShell
Remove-Item var/play.db, var/play.db-wal, var/play.db-shm -ErrorAction SilentlyContinue
```

## 4. 플레이 방법

1. 챕터 목록에서 **이어서 하기** 또는 열린 챕터를 고른다.
2. 왼쪽의 목표·개념을 읽고, 오른쪽 편집기에 코드를 쓴다.
3. **실행**(편집기 안에서 `Ctrl+Enter`)으로 코드를 돌려 출력과 에러를 확인한다. 실행은 판정하지 않고 별·진행도 바꾸지 않는다.
4. 준비되면 **제출**(`Ctrl+Shift+Enter`)을 누른다. 제출은 실행한 뒤에만 할 수 있고, 실행 뒤 코드를 고치면 다시 실행해야 한다. 제출이 클리어 판정을 한다.
5. 실패하면 판정·에러 탭의 이유와 해설을 보고 고친다. 막히면 힌트를 연다(힌트를 열면 받을 수 있는 별이 1개 줄어든다).
6. 통과하면 별을 받고 다음 스테이지가 열린다. 별은 만족한 조건 수다: 통과, 힌트 없이, 보너스 조건(최대 3개).

캐릭터 조작형 스테이지는 실행·제출 결과가 애니메이션으로 재생된 뒤 출력(실행) 또는 판정(제출)이 나온다. 쓸 수 있는 함수는 결과 영역의 **게임 API** 탭에 있다.

## 5. 개발 명령

`backend/`에서:

| 명령 | 내용 |
| --- | --- |
| `uv run play serve` | API 서버(개발 모드는 DB 업그레이드와 스테이지 동기화를 먼저 한다) |
| `uv run play db upgrade` | DB 마이그레이션만 실행 |
| `uv run play content sync` | 스테이지 파일을 DB에 반영 |
| `uv run play content check` | 전체 스테이지 검사(모범 답안 별 3개, 시작 코드 실패) |
| `uv run play judge <stage.yaml> <answer.py>` | 스테이지 하나를 답안 파일로 판정, 결과 JSON 출력 |
| `uv run pytest` | 서버 시험 |
| `uv run ruff check`, `uv run ruff format --check` | 린트, 포맷 확인 |

`frontend/`에서:

| 명령 | 내용 |
| --- | --- |
| `npm run dev` | 화면 개발 서버(`/api` 요청은 127.0.0.1:8000으로 넘긴다) |
| `npm test` | 화면 시험(Vitest) |
| `npm run lint`, `npm run typecheck` | 린트, 타입 검사 |
| `npm run build` | 배포용 빌드(`frontend/dist/`) |

예: 스테이지 하나 판정

```bash
cd backend
# answer.py에 print("Hello, Python!") 한 줄을 써 두고
uv run play judge ../content/chapters/ch01/s01.yaml answer.py
```

## 6. 설정(환경 변수)

모두 기본값이 있어 설정하지 않아도 된다.

| 이름 | 기본값 | 설명 |
| --- | --- | --- |
| `PLAY_ENV` | `dev` | `dev`, `prod`. `prod`에서는 로컬 실행기를 쓸 수 없어 서버가 시작하지 않는다 |
| `PLAY_EXECUTOR` | `local` | 코드 실행기. 컨테이너 실행기(`container`)는 아직 없다 |
| `PLAY_DATABASE_URL` | `sqlite:///{저장소}/var/play.db` | DB 연결 주소 |
| `PLAY_CONTENT_DIR` | `{저장소}/content` | 스테이지 폴더 |
| `PLAY_MAX_CONCURRENCY` | `4` | 동시 실행 수 |
| `PLAY_TIME_LIMIT_SEC` | `2` | 제출당 실행 시간 제한(초) |
| `PLAY_MEMORY_LIMIT_MB` | `128` | 메모리 한도(MB) |

## 7. 폴더 구조

```
play-python/
├── backend/            # Python 3.14, FastAPI, SQLAlchemy, 실행기·판정
│   ├── src/play/       # 서버 코드(api, judge, executor, sandbox, content)
│   ├── alembic/        # DB 마이그레이션
│   └── tests/          # pytest
├── frontend/           # React + TypeScript + Vite, CodeMirror 6
├── content/            # 스테이지 YAML(chapters/ch01~ch06), 에러 해설(errors.yaml)
├── docs/               # 기획·설계·기능 정의서·개발 명세·개발 이슈
└── var/                # 개발 DB, 실행 임시 폴더(git 제외)
```

스테이지를 고치거나 추가하는 규칙은 `docs/2.feature/M4_콘텐츠 기능 정의서.md` 4절, 데이터 형식은 `docs/1.architecture/02_도메인 모델 및 데이터 포맷.md`에 있다. 고친 뒤에는 `uv run play content check`를 돌린다.

## 8. 주의

- **로컬 실행기는 격리가 아니다.** 플레이어 코드를 별도 프로세스에서 시간·메모리·하위 프로세스 수를 제한해 실행하지만, 네트워크와 파일 접근은 막지 않는다. 본인 PC에서 본인 코드를 실행하는 용도로만 쓴다. 외부에 공개하는 서버로 띄우지 않는다(공개용 컨테이너 실행기는 이후 단계 M6).
- API 서버와 화면 개발 서버는 127.0.0.1에만 열린다.

## 9. 문제 해결

| 증상 | 확인 |
| --- | --- |
| 화면에 "서버에 연결하지 못했다" | API 서버(터미널 1)가 켜져 있는지 확인한다 |
| `npm run dev`가 실행되지 않거나 문법 오류 | `node --version`이 24.18.0인지 확인한다(nvm-windows는 `nvm use 24.18.0`) |
| `Port 5173 is in use` / 8000 포트 사용 중 | 이미 켜진 서버가 있다. 해당 터미널에서 `Ctrl+C`로 멈춘다 |
| 모든 실행이 "프로그램이 결과를 남기지 않고 끝났다" | Python 3.14가 설치되어 있는지 확인한다. 실행기는 가상환경이 아닌 기본 Python 3.14로 플레이어 코드를 돌린다 |
| 진행이 이상하게 꼬였다 | 3절 "처음부터 다시 플레이하기"로 DB를 지운다 |
