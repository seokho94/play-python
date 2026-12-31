# play-python

## 프로젝트 현황

<!-- 무엇을 누구를 위해 만드는지 한 문단으로 적는다. 주 사용 환경, 현재 마일스톤과 상태, 다음 할 일. -->

웹에서 Python 코드를 작성해 서버에서 실행하고 판정받는 공개 학습 게임이다(혼합형: 문제 풀이형 + 캐릭터 조작형). 기획·설계 문서(01~04)를 2026-12-22에 작성했다. M1(실행기와 판정)을 2026-12-22에 완료했다(AC-01~24 통과, main 반영). M2(웹 플레이)를 2026-12-22에 완료했다(AC-01~24 통과, main 반영). M3(캐릭터 조작형)를 2026-12-22에 완료했다(AC-01~16 통과, main 반영). 게임 API는 9개 함수, 세계관은 "마법 학교"(C2). M4(콘텐츠)를 2026-12-22에 완료했다(챕터 6개·스테이지 60개, AC-01~09 통과, main 반영). 콘텐츠는 Claude Code 세션이 직접 썼고 AI 작성 도구(F8)는 보류했다. M7(화면 디자인, "밤의 마법 학교")을 2026-12-22에 완료했다(AC-01~10 통과, main 반영). 중간점검 수정으로 M8(실행과 제출 분리, 성공 창 버튼·여백)과 M9(별점 규칙, 실행 후 제출, 챕터 요약 버튼, Button 컴포넌트, 결과 영역 스크롤)를 완료했다(main 반영). M10(콘텐츠 2, 챕터 7~12·스테이지 60개 추가, 모두 120개)을 2026-12-22에 완료했다(AC-01~07 통과, main 반영). 남은 웹 작업은 M11(플레이 개선) → M12(좁은 화면) → M5(계정) 순서로 진행한다. M11(함수 실행 안내, 판정 값 Python 표기), M12(좁은 화면: 768px 이상 지원, 360px까지 가로 스크롤 없음), M5(계정: 브라우저별 게스트, Google 로그인, 게스트 진행 이전, 제출 기록), M13(페이지 전환: 로딩 글자 0.3초 지연, 페이드인, 스테이지 화면 코드 미리 받기), M14(편집기 선택 표시)를 완료했다(2026-12-23 main 반영, 원격 push). 던전(F10, M15~M17) 기획·설계를 2026-12-23에 마쳤다(`docs/0.reference/던전 조사.md`, 기획·설계서 3.5절, 01 DGN, 02 2.1절, 03 5.1·5.2절, 04 S07·S08). M15(던전 1: 층 6 × 방 5, 영역별 잠금, 던전 기록, S07·S08)를 2026-12-23에 완료했다(AC-01~10 통과, main 반영, 원격 push). M16(숨은 맵)과 M17(효율 문제: 큰 숨은 입력, 스테이지 시간 제한, 느린 풀이 검사)을 2026-12-23에 완료했다(main 반영, 원격 push). 코드 리뷰(공통 코드, 하드 코딩, 공통 컴포넌트, 디자인 시스템) 결과로 M18(리팩터링)을 2026-12-23에 완료했다(AC-01~11 통과, main 반영, 원격 push). M18이 범위 밖으로 남긴 실행 상태 문구 통합·창 포커스·CSS 파일 나누기를 M19(리팩터링 2)로 2026-12-24에 완료했다(AC-01~12 통과, main 반영, 원격 push). 개념 학습 개편(F11)을 2026-12-24에 정했다(`docs/0.reference/개념 학습 조사.md` 추천 순서: M20 새 스테이지 유형 → M21 챕터 1~4 재배치 → M22 챕터 5~12 → M23 오개념 피드백 → M24 실행 따라가기). 예측 별점(L4)을 2026-12-24에 정했다(맞힘 + 힌트 없이 + 첫 답). M20(새 스테이지 유형: 예측·빈칸·고치기)을 2026-12-24에 구현했다(AC-01~09 통과, main 반영, 원격 push). AC-10은 콘텐츠 검사 시험 2개가 기존 효율 방 `dg04-r01`의 시간 기준(모범 답안 ≤ 제한의 절반) 흔들림으로 가끔 실패한다(M20 이슈 6, main도 같은 측정값, 조치는 사용자 결정 대기). 2026-12-24에 수업 화면은 챕터 첫머리(L3), 기존 스테이지는 그대로 두고 새 유형 끼워 넣기(L2), 9장 전 함수 테스트 유지(L5)로 정했다. M21(챕터 1~4 재배치: 수업 화면 S10, 챕터당 새 유형 5개 끼워 넣기, 학교 140개)을 2026-12-24에 구현했다(main 반영, 원격 push). 2026-12-30에 M22를 M21과 같은 방식으로 정했다. M22(챕터 5~12 재배치: 챕터마다 수업, 챕터당 새 유형 5개, 학교 180개)를 2026-12-30에 구현했다(main 반영, 원격 push). M23(오개념 피드백) 기능 정의서를 2026-12-30에 썼고 O1~O3를 2026-12-31에 추천안대로 정했다. M23(오개념 13종, 결과 영역 "짚어 볼 점", 에러 해설 4종 추가)을 2026-12-31에 구현했다(브랜치 `m23-misconceptions`, main 반영 전). M5 실제 Google 로그인을 2026-12-30에 확인했다(동의·토큰 교환·계정 생성·게스트 합치기, M5 개발 명세 2.1절). 화면 개발은 Node 24.18.0(nvm-windows로 전역 선택, 2026-12-22 확인)을 쓴다.

- 기준 문서: `docs/1.architecture/play-python 기획·설계서.md`(2026-12-22, 결정 Q1~Q5 반영, 마일스톤 M1~M6)
- 설계 문서: `docs/1.architecture/01_요구사항 정의서.md`~`04_화면 설계.md`
- M1: `docs/2.feature/M1_실행기와 판정 기능 정의서.md`, `docs/3.specification/M1_실행기와 판정 개발 명세.md`, `docs/4.issue/M1_개발 이슈.md`
- M2: `docs/2.feature/M2_웹 플레이 기능 정의서.md`, `docs/3.specification/M2_웹 플레이 개발 명세.md`, `docs/4.issue/M2_개발 이슈.md`
- M3: `docs/2.feature/M3_캐릭터 조작형 기능 정의서.md`, `docs/3.specification/M3_캐릭터 조작형 개발 명세.md`, `docs/4.issue/M3_개발 이슈.md`
- M4: `docs/2.feature/M4_콘텐츠 기능 정의서.md`, `docs/3.specification/M4_콘텐츠 개발 명세.md`, `docs/4.issue/M4_개발 이슈.md`
- M7: `docs/2.feature/M7_화면 디자인 기능 정의서.md`, `docs/3.specification/M7_화면 디자인 개발 명세.md`(화면 캡처 포함), `docs/4.issue/M7_개발 이슈.md`
- M8: `docs/2.feature/M8_실행과 제출 기능 정의서.md`, `docs/3.specification/M8_실행과 제출 개발 명세.md`, `docs/4.issue/M8_개발 이슈.md`
- M9: `docs/2.feature/M9_중간점검 수정 기능 정의서.md`, `docs/3.specification/M9_중간점검 수정 개발 명세.md`, `docs/4.issue/M9_개발 이슈.md`
- M10: `docs/2.feature/M10_콘텐츠 2 기능 정의서.md`, `docs/3.specification/M10_콘텐츠 2 개발 명세.md`, `docs/4.issue/M10_개발 이슈.md`
- M11: `docs/2.feature/M11_플레이 개선 기능 정의서.md`, `docs/3.specification/M11_플레이 개선 개발 명세.md`, `docs/4.issue/M11_개발 이슈.md`
- M12: `docs/2.feature/M12_좁은 화면 기능 정의서.md`, `docs/3.specification/M12_좁은 화면 개발 명세.md`, `docs/4.issue/M12_개발 이슈.md`
- M5: `docs/2.feature/M5_계정과 서버 저장 기능 정의서.md`, `docs/3.specification/M5_계정과 서버 저장 개발 명세.md`, `docs/4.issue/M5_개발 이슈.md`
- M13: `docs/2.feature/M13_페이지 전환 기능 정의서.md`, `docs/3.specification/M13_페이지 전환 개발 명세.md`, `docs/4.issue/M13_개발 이슈.md`
- M14: `docs/2.feature/M14_편집기 선택 표시 기능 정의서.md`, `docs/3.specification/M14_편집기 선택 표시 개발 명세.md`, `docs/4.issue/M14_개발 이슈.md`
- 던전(F10): `docs/0.reference/던전 조사.md`, M15: `docs/2.feature/M15_던전 1 기능 정의서.md`, `docs/3.specification/M15_던전 1 개발 명세.md`, `docs/4.issue/M15_개발 이슈.md`
- M16: `docs/2.feature/M16_던전 2 기능 정의서.md`, `docs/3.specification/M16_던전 2 개발 명세.md`, `docs/4.issue/M16_개발 이슈.md`
- M17: `docs/2.feature/M17_던전 3 기능 정의서.md`, `docs/3.specification/M17_던전 3 개발 명세.md`, `docs/4.issue/M17_개발 이슈.md`
- M18: `docs/2.feature/M18_리팩터링 기능 정의서.md`, `docs/3.specification/M18_리팩터링 개발 명세.md`, `docs/4.issue/M18_개발 이슈.md`
- M19: `docs/2.feature/M19_리팩터링 2 기능 정의서.md`, `docs/3.specification/M19_리팩터링 2 개발 명세.md`, `docs/4.issue/M19_개발 이슈.md`
- M20: `docs/2.feature/M20_새 스테이지 유형 기능 정의서.md`, `docs/3.specification/M20_새 스테이지 유형 개발 명세.md`, `docs/4.issue/M20_개발 이슈.md`
- M21: `docs/2.feature/M21_챕터 1~4 재배치 기능 정의서.md`, `docs/3.specification/M21_챕터 1~4 재배치 개발 명세.md`, `docs/4.issue/M21_개발 이슈.md`
- M22: `docs/2.feature/M22_챕터 5~12 재배치 기능 정의서.md`, `docs/3.specification/M22_챕터 5~12 재배치 개발 명세.md`, `docs/4.issue/M22_개발 이슈.md`
- M23: `docs/2.feature/M23_오개념 피드백 기능 정의서.md`, `docs/3.specification/M23_오개념 피드백 개발 명세.md`, `docs/4.issue/M23_개발 이슈.md`
- 사전 조사: `docs/0.reference/`
  - `아이디어 정리.md`: 컨셉, 판정 방식 5가지
  - `파이썬 기초 조사.md`: 기초 문법 주제, 챕터 순서
  - `기술 스택 조사.md`: 계층별 후보와 추천안, 확인 항목 T1~T8
  - `개념 학습 조사.md`: "코딩 테스트 느낌" 진단, 개념 학습형 개편안 A~D, 사용자 결정 L1~L6(2026-12-24, 결정 대기)
- 실행 방법: `README.md`(명령·설정이 바뀌면 함께 고친다)
- 공통 작업 규칙: `.claude/rules/set-claude.md`(set-claude가 관리)

## 개발 명령

<!-- 작업을 확인하는 명령을 `| 명령 | 내용 |` 표로 적는다: 설치, 실행, 전체 테스트, 테스트 하나만 돌리기, 린트·타입 검사. 실행에 필요한 전제(런타임 버전, 환경 변수, 포트)도 적는다. -->

전제: Python 3.14, uv, Node 24.18.0. 환경 변수는 모두 기본값이 있다(`docs/1.architecture/03_시스템 설계.md` 8절). 개발 DB는 `var/play.db`(처음 상태로 돌리려면 서버를 멈추고 `var/play.db*` 삭제).

`backend/`에서:

| 명령 | 내용 |
| --- | --- |
| `uv sync` | 의존성 설치 |
| `uv run play serve` | DB 업그레이드 → 스테이지 동기화 → API 서버 127.0.0.1:8000 |
| `uv run play db upgrade` | 마이그레이션 |
| `uv run play content sync` | 스테이지 파일 → DB |
| `uv run play judge <stage.yaml> <answer.py> [--hints N]` | 스테이지 하나 판정, 결과 JSON |
| `uv run play content check` | 전체 스테이지 검증(학교 180 + 던전 30, 모범 답안 별 3개·오개념 패턴 없음, 시작 코드 실패), 수업 예제 실행(12장), `errors.yaml`·`misconceptions.yaml` 검사 |
| `uv run pytest` | 전체 시험 |
| `uv run pytest tests/test_judge.py -k 별점` | 일부 시험 |
| `uv run ruff check`, `uv run ruff format --check` | 린트, 포맷 |

`frontend/`에서:

| 명령 | 내용 |
| --- | --- |
| `npm install` | 의존성 설치 |
| `npm run dev` | 화면 개발 서버 127.0.0.1:5173(`/api`는 8000으로 프록시). API 서버를 먼저 띄운다 |
| `npm test` | 화면 시험(Vitest) |
| `npm run lint`, `npm run typecheck`, `npm run build` | 린트, 타입 검사, 빌드 |

## 관례

<!-- 코드만 봐서는 모르는 결정을 적는다: 정해 둔 헬퍼·패턴, 배포 방식, 따라 하면 안 되는 옛 코드, 다른 커밋 형식. 폴더 구조·모듈 목록·의존성처럼 코드에서 알 수 있는 것은 적지 않는다. 일부 폴더에만 해당하는 규칙은 `.claude/rules/{주제}.md`에 `paths`를 붙여 둔다. -->

- `backend/src/play/sandbox/`는 플레이어 프로세스에 복사되어 돈다. 표준 라이브러리만 쓰고 `play` 패키지의 다른 모듈을 불러오지 않는다.
- 기대값(기대 출력, 테스트 기대값)과 숨은 맵은 ExecJob에 넣지 않는다. 실행기 작업의 `grid`는 `Grid.public()`·`single()`로 맵 한 장만 담는다. 비교는 `judge/`에서만 한다.
- 판정 값 비교는 타입을 구분한다(`judge/values.py`). Python `==`로 바꾸지 않는다.
- 화면에 보이는 판정 값은 서버가 만든 Python 표기(`*_repr`)를 쓴다. JSON 값은 `6.0`과 `6`을 구분하지 못한다.
- 화면 코드 포맷터는 없다(eslint만). prettier를 돌리지 않는다.
- ruff가 Python 3.14 기준으로 `except A, B:`(괄호 없음)로 포맷한다. 그대로 둔다.
- 실행기 시험은 실제 하위 프로세스를 띄운다. 모의 객체로 바꾸지 않는다.
- 스키마 변경은 Alembic 마이그레이션으로만 한다(`uv run alembic revision --autogenerate -m ... --rev-id 000N`, `backend/`에서).
- 판정이 있는 API는 동기 함수로 둔다(FastAPI 스레드 풀). 판정 중에는 DB 쓰기를 열지 않는다.
- 사용자 의존성은 `api/deps.py`의 `UserDep` 하나다. 세션 쿠키(`play_session`) → `sessions`(토큰 SHA-256만 저장) → 사용자. 쿠키가 없으면 브라우저별 게스트를 만든다. 리디렉션을 직접 돌려주는 경로(`auth_routes.py`)는 쿠키를 응답에 직접 단다(의존성의 `Response` 쿠키가 붙지 않는다).
- 화면은 `/api/me` 한 번이 끝난 뒤 다른 요청을 보낸다(`SummaryContext`의 `ready`). 쿠키 없는 요청이 동시에 나가면 게스트가 여럿 생긴다. StrictMode가 effect를 두 번 돌리므로 요청은 `useRef`로 하나만 만든다.
- `users` 표는 batch(표 다시 만들기)로 고치지 않는다. progress·submissions 외래 키 때문에 SQLite에서 실패한다. 열 추가는 `op.add_column`으로 한다.
- 마이그레이션 시험은 빈 DB가 아니라 진행·제출 행이 있는 DB에서 올린다(`test_auth.py`).
- 로딩 표시는 `Loading` 하나로 한다(0.3초 지연). 화면 페이드인은 `main.page`·`main.stage-page` CSS가 맡는다. 스테이지 화면은 창 높이에 맞추므로 `transform` 애니메이션을 걸지 않는다(스크롤 막대가 생긴다).
- 확장 프로그램이 조작하는 탭은 타이머가 늦게 돈다. 화면 시간 측정은 순서로 판단하고 절대 시간은 믿지 않는다.
- SPA 밖으로 나가는 버튼 모양 링크(Google 로그인)는 `ButtonAnchor`를 쓴다.
- "실행"(`/runs`)은 판정·기록이 없고 함수 테스트 입력을 쓰지 않는다. "제출"(`/submissions`)만 별·진행·제출 기록을 바꾼다.
- FastAPI 의존성은 `Annotated[..., Depends()]` 별칭으로 쓴다(ruff B008).
- 화면 확인 창은 `window.confirm` 대신 `ConfirmModal`을 쓴다. 창의 처음 포커스는 `Modal` 안 버튼에 `data-autofocus`를 붙여 정한다(없으면 첫 요소). 포커스 가두기·돌려주기는 `Modal`이 한다(M19).
- 오개념 피드백(M23): 알아보기는 `judge/misconceptions.py`(코드 ast, 에러·상태, 공개용 판정 결과만), 문구는 `content/misconceptions.yaml`(키 = `KEYS`, 파일 순서 = 우선순위, 최대 2개). 실행과 통과 못한 제출에만 붙이고 판정·별은 바꾸지 않는다. 숨은 케이스·비공개 기대 출력·모범 답안을 넘기지 않는다(`routes._misconceptions`가 화면에 보내는 값으로 `PublicCheck`를 만든다). 모범 답안에서 코드 패턴이 잡히면 `content check`가 실패한다. 작성 규칙은 M4 정의서 4.3절.
- 에러 탭 문구(해설)는 `content/errors.yaml` 하나에서 온다. 실행 상태별 해설 키는 `content/errors.py`의 `STATUS_GUIDE_KEY`다. 화면에 상태 문구를 따로 두지 않는다(M19).
- 버튼은 `frontend/src/components/Button.tsx`의 `Button`·`ButtonLink`로만 만든다. `<button>`을 직접 쓰거나 링크에 `className="button"`을 주면 `Button.test.tsx`가 실패한다.
- 창·배지·카드 제목·돌아가기 링크·진행 막대·안내 상자·성공 조건 목록은 `Modal`·`Badge`(`PassBadge`·`BossBadge`)·`InfoCard`(`CardTitle`)·`BackLink`·`ProgressCard`(`ProgressBar`)·`Callout`·`ConditionList`로만 만든다. 별 하나는 `Icon name="star"`다. 어기면 `shared-components.test.ts`가 실패한다(M18).
- 화면 데이터는 `lib/useApi.ts`의 `useApi`로 불러온다(`SummaryContext`만 예외). 오류 화면은 `PageError`다. 알림 표시 시간은 `Toast`의 `durationMs`·`onClose`(고정 함수)로 준다.
- 화면 경로는 `lib/paths.ts`의 `paths`로만 만든다. 스테이지 ID 모양(`split("-")`)으로 챕터를 판단하지 않는다(서버 `next_new_chapter`).
- 크기(4px 초과)·글자 굵기·z-index·움직임 시간은 `tokens.css` 변수로 쓴다. `design-tokens.test.ts`가 막는다. 4px 이하(테두리·정렬 보정)와 `@media` 조건은 예외다(M18).
- 최대 별은 서버 `judge/stars.py`의 `MAX_STARS`, 화면 `lib/stars.ts`의 `MAX_STARS`다(같은 값). 영역 이름은 서버 `play/areas.py`의 `Area`를 쓴다.
- 별점 = 만족한 조건 수(통과, 힌트 없이, 보너스). 제출은 화면에서 지금 코드로 실행한 뒤에만 켜진다(`submitBlock`).
- 화면 색은 `frontend/src/styles/tokens.css`(CSS 변수)와 `frontend/src/game/palette.ts`(Canvas)에만 둔다. 다른 파일에 색 값을 쓰면 `tokens-only.test.ts`가 실패한다. 색을 바꾸면 `contrast.test.ts`(글자 4.5:1, 요소 3:1)가 통과하는지 본다.
- 화면 CSS는 `styles/` 파일별로 둔다(M19). 불러오는 순서는 `styles/index.css`만 정한다. 새 CSS 파일은 `index.css`와 `structure.test.ts`의 순서 목록에 함께 넣는다. 규칙을 다른 파일로 옮길 때는 같은 구체성 규칙의 앞뒤가 바뀌지 않는지 본다.
- 좁은 화면 규칙은 `responsive.css`의 `@media (max-width: 1023px)`·`(max-width: 640px)` 두 곳에만 둔다. 좁은 폭 확인은 확인용 화면 서버 페이지의 iframe 폭을 바꿔서 한다(Chrome 창은 약 500px 아래로 줄지 않는다).
- 편집기 줄 배경(커서 줄 등)은 반투명으로 둔다. CodeMirror는 선택을 글자 뒤 층에 그려서 불투명한 줄 배경이 선택을 덮는다(M14).
- Claude in Chrome 확장이 끊겨 있으면 Chrome DevTools 도구(`isolatedContext`)로 확인한다.
- 코드 글꼴은 합자를 끈다(`font-feature-settings: "calt" 0`). 학습자가 `!=`를 `≠`로 오해하지 않게 한다.
- Vitest는 `css: true`다. 끄면 CSS `?raw` 가져오기가 빈 문자열이 되어 토큰 시험이 거짓 통과한다.
- 사용자가 개발 서버(8000·5173)를 띄워 두었을 수 있다. 확인용 서버는 다른 포트(8001·5174, Vite는 `--bypass-lock`)와 DB 사본으로 띄우고, 사용자 서버는 멈추지 않는다. 쿠키는 포트를 구분하지 않으므로 확인용 화면은 `localhost:5174`로 열고 끝에 로그아웃으로 쿠키를 지운다.
- TypeScript는 6.0을 쓴다. typescript-eslint가 6.1 미만만 지원한다.
- 게임 규칙은 `backend/src/play/sandbox/game.py` 하나다. 실행기 안과 서버 재적용이 같이 쓰므로 표준 라이브러리만 쓴다.
- 캐릭터 조작형 판정은 서버 재적용 결과(`replay`)로만 한다. 실행기가 보고한 `stop_reason`·상태를 쓰지 않는다.
- 화면 재생 로직은 `frontend/src/game/frames.ts`(순수 함수)에 두고, Canvas 컴포넌트는 그리기만 한다.
- 효율 문제(M17): 큰 입력은 값을 그대로 쓰거나 케이스 `generate`(생성기, 러너가 실행)로 만든다. 기대값은 모범 답안을 돌려 적는다. `slow_solution`을 함께 적고, `content check`가 모범 답안 ≤ 시간 제한의 절반, 느린 풀이 실패를 본다. 입력 크기는 느린 풀이와 수십 배 이상 차이 나게 정한다.
- 학교와 던전은 `chapters.area`로 나눈다. 잠금·이어서 하기·별 합계·다음 스테이지는 `progress.Course`가 영역마다 따로 계산한다. 학교 잠금이 던전 때문에 바뀌면 안 된다(`test_dungeon.py`).
- 던전 방 작성 규칙: 보스 방 제목에 `보스:` 같은 접두어를 쓰지 않는다(화면이 배지로 붙인다). 힌트 1개, 보너스 조건 없음, 함수 테스트 숨은 케이스 3개 이상(로더가 막는다). 별 3 = 완벽 클리어, 그 밖 = 클리어. 기대값은 모범 답안을 돌려 뽑는다. 캐릭터 방은 숨은 맵 1장 이상(M16, 로더가 막는다)과 필수 `while`·`if`·`max_lines`로 순서 나열을 막는다. 숨은 맵마다 모범 답안 행동 수와 공개 순서 그대로 실패를 확인한다.
- 새 유형(M20): 예측(`type: predict`)은 실행기 없이 `POST /answers`로 판정하고, 정답은 `content check`가 `starter_code`를 실제로 실행해 보증한다. 예측 스테이지는 클리어 전 `/runs` 409, `/submissions`·`/draft` 400이다. 빈칸(`kind: blank`)·고치기(`kind: change`)는 시작 코드와 글자로 비교하는 정적 판정이다(`judge/template_checks.py`). 작성 규칙은 M4 정의서 4.1절, 견본은 `backend/tests/test_stage_types.py`.
- 예측 금지 필드는 값으로 검사한다. DB에는 기본값까지 담은 `model_dump`가 저장되어 `model_fields_set`이 다시 읽을 때 모든 필드가 된다(M20 이슈 1).
- 수업(M21): `chapter.yaml`의 `lesson`(주제 3~5개, 예제 15줄 이하·입력 없이 실행). 끼워 넣는 스테이지는 `s{nn}a.yaml`로 기존 `s{nn}` 뒤에 둔다. 기존 파일 이름을 바꾸면 스테이지 ID가 바뀌어 진행 기록이 끊긴다. 챕터 저장본은 `exclude_none`으로 만들어 수업 없는 챕터의 버전 해시를 지킨다. 작성 규칙은 M4 정의서 4.2절. 모든 학교 챕터(1~12장)에 수업이 있다(M22). 캐릭터 조작 챕터의 끼워 넣기·수업 예제는 게임 함수 없이 쓴다(예측 판정·수업 실행에 맵이 없다).
- 스테이지 작성 규칙은 `docs/2.feature/M4_콘텐츠 기능 정의서.md` 4절을 따른다(새 개념 1개, 함수 틀은 시작 코드로 제공, 숨은 케이스 1개 이상, 맵 12×7·행동 100 이하). 집합·객체는 판정 값(JSON)이 아니므로 정렬 리스트를 돌려주게 하거나 출력으로 판정한다(M10). 스테이지를 고치면 `uv run play content check`를 돌린다.

## 주의

<!-- 하면 안 되는 일, 코드가 오해를 부르는 곳, 두 번 바로잡은 것을 적는다. 예외 없이 막아야 하면 `.claude/settings.json`의 deny 규칙이나 훅으로 옮긴다. -->

- Google 보안 비밀(`PLAY_GOOGLE_CLIENT_SECRET`)은 저장소 맨 위 `.env`에만 둔다. API 서버가 시작할 때 읽는다. Claude는 `.env`를 읽지 않는다.
- 플레이어 코드는 API 서버 프로세스에서 `exec`·`eval`로 실행하지 않는다. 실행기에서 별도 프로세스로만 실행한다.
- 플레이어 프로세스는 가상환경 `python.exe`가 아니라 기본 인터프리터로 띄운다. 가상환경 실행 파일은 하위 프로세스를 만들어 Job Object 제한(프로세스 1개)에 걸린다.
- 개발은 Docker 없이 로컬 프로세스 실행기와 SQLite로 한다. 로컬 프로세스 실행기는 격리가 아니므로 외부 공개 서버에서 쓰지 않는다(운영은 컨테이너 실행기, M6).
- DB 전용 기능(PostgreSQL `JSONB` 연산자 등)을 쓰지 않는다. SQLite와 운영 DB를 연결 주소만 바꿔 전환한다.
- 판정에 쓰는 난수는 시드를 고정한다.
- `backend/alembic.ini`에 한글을 쓰지 않는다. Alembic이 cp949로 읽어 실패한다.
- 스테이지 YAML에서 `: `나 `#`가 든 문자열(코드 조각이 든 힌트 등)은 따옴표나 `|` 블록으로 쓴다. 안 그러면 매핑·주석으로 읽힌다.
- 스테이지 상세 API에 `solution`, 숨은 케이스, 비공개 기대 출력, 변수 기대값, 열지 않은 힌트, 예측 `answer`·`explain`을 넣지 않는다(`api/routes.py` `public_checks`, `get_stage`). 틀린 예측 답 응답에도 정답 정보를 넣지 않는다.
