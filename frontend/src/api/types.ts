// 서버 응답 타입(backend/src/play/api/schemas.py, judge/service.py와 맞춘다)

export interface ChapterSummary {
  id: string;
  title: string;
  locked: boolean;
  stage_count: number;
  cleared_count: number;
  stars: number;
  max_stars: number;
}

export interface DungeonSummary {
  rooms_total: number;
  rooms_cleared: number;
  bosses_total: number;
  bosses_defeated: number;
}

export interface ChaptersResponse {
  user: { display_name: string };
  total_stars: number;
  /** 던전 기록(M15). 학교 별 합계와 따로다 */
  dungeon: DungeonSummary;
  continue_stage_id: string | null;
  continue_stage_title: string | null;
  chapters: ChapterSummary[];
}

export type StageState = "locked" | "open" | "cleared";

export interface StageSummary {
  id: string;
  title: string;
  type: string;
  goal: string;
  state: StageState;
  best_stars: number;
}

export interface ChapterDetail {
  id: string;
  position: number;
  title: string;
  intro: string;
  locked: boolean;
  stages: StageSummary[];
  /** 수업 주제 수(M21). 수업이 없으면 0 */
  lesson_topics: number;
}

/** 수업 화면(M21) */
export interface LessonSection {
  title: string;
  body: string;
  example: string | null;
}

export interface LessonResponse {
  chapter_id: string;
  chapter_position: number;
  chapter_title: string;
  sections: LessonSection[];
  /** 챕터의 열린 미완료 첫 스테이지, 없으면 첫 스테이지 */
  first_stage_id: string;
}

export interface PublicCase {
  args: unknown[];
  kwargs: Record<string, unknown>;
  expected: unknown;
  /** 서버가 만든 Python 표기(M11). JSON으로는 6.0과 6이 구분되지 않는다 */
  args_repr?: string;
  expected_repr?: string;
}

export type GameGoal = "reach_exit" | "collect_all" | "defeat_all";

export interface Grid {
  map: string;
  dir: Direction;
  max_actions: number;
}

export type Direction = "N" | "E" | "S" | "W";

export interface PublicCheck {
  id: string;
  kind: "output" | "function" | "variable" | "code" | "game" | "blank" | "change";
  bonus: boolean;
  expected?: string;
  name?: string;
  cases?: PublicCase[];
  hidden_count?: number;
  require?: string[];
  forbid?: string[];
  max_lines?: number | null;
  goal?: GameGoal;
}

export interface StageDetail {
  id: string;
  chapter_id: string;
  chapter_title: string;
  chapter_position: number;
  stage_position: number;
  type: string;
  title: string;
  goal: string;
  concept: string;
  starter_code: string;
  draft_code: string | null;
  checks: PublicCheck[];
  hints_total: number;
  hints_opened: string[];
  grid: Grid | null;
  progress: { cleared: boolean; best_stars: number; hints_opened: number };
  next_stage_id: string | null;
  /** 다음 스테이지가 다른 챕터에 있는가(M18) */
  next_new_chapter: boolean;
  /** M15: 던전 방이면 dungeon. 던전 방이면 chapter_position은 층 번호 */
  area: Area;
  is_boss: boolean;
  /** 숨은 맵 장 수(M16). 맵 자체는 오지 않는다 */
  hidden_maps: number;
  /** 효율 문제(M17): 적용되는 시간 제한(초), 큰 숨은 입력 수 */
  time_limit_sec: number;
  large_cases: number;
  efficiency: boolean;
  /** 예측 스테이지 출력 선택지(M20). 정답 번호·설명은 오지 않는다 */
  choices?: string[] | null;
}

export type Area = "school" | "dungeon";

export interface ExecError {
  type: string;
  message: string;
  line: number | null;
}

export interface CaseResult {
  index: number;
  args: unknown[];
  kwargs: Record<string, unknown>;
  expected: unknown;
  actual: unknown;
  passed: boolean;
  error: string | null;
  args_repr?: string;
  expected_repr?: string;
  actual_repr?: string | null;
}

export interface CheckResult {
  id: string;
  kind: string;
  passed: boolean;
  bonus: boolean;
  message: string;
  expected: unknown;
  cases: CaseResult[] | null;
}

export interface ErrorGuide {
  key: string;
  title: string;
  explain: string;
  hint: string;
}

/** 알아본 오개념(M23). 실행과 통과 못한 제출에만 온다 */
export interface Misconception extends ErrorGuide {
  line: number | null;
}

/** 서버 재적용 이벤트(M3 정의서 3.2절) */
export interface GameEvent {
  action: "move" | "turn_left" | "turn_right" | "attack" | "pick";
  pos: [number, number];
  dir: Direction;
  actions: number;
  bump?: boolean;
  miss?: boolean;
  tile?: { at: [number, number]; to: string };
}

export interface GameSummary {
  pos: [number, number];
  dir: Direction;
  actions: number;
  max_actions: number;
  stop_reason: "bump" | "max_actions" | "invalid" | null;
  coins: [number, number];
  monsters: [number, number];
}

export type ExecStatus = "ok" | "error" | "timeout" | "memory" | "internal";

/** 제출 결과: 실행 결과에 판정·진행을 더한다 */
export interface SubmissionResult extends RunResult {
  passed: boolean;
  stars: number;
  checks: CheckResult[];
  progress: { cleared: boolean; best_stars: number };
  next_stage_id: string | null;
  next_new_chapter: boolean;
  submission_id: number;
  hints_opened: number;
  area: Area;
  is_boss: boolean;
  /** 던전 방 제출 뒤 층 기록(M15). 학교면 null */
  floor: FloorResult | null;
}

export interface FloorResult {
  id: string;
  number: number;
  title: string;
  boss_defeated: boolean;
  conquered: boolean;
  rooms_cleared: number;
  rooms_total: number;
}

/** 실행 결과(M8): 판정 없이 관찰값만 */
export interface RunResult {
  status: ExecStatus;
  stdout: string;
  stdout_truncated: boolean;
  stderr: string;
  error: ExecError | null;
  error_guide: ErrorGuide | null;
  /** M23 전 제출 기록에는 없다 */
  misconceptions?: Misconception[];
  events: GameEvent[] | null;
  game: GameSummary | null;
  duration_ms: number;
}

export interface HintsResponse {
  hints_opened: string[];
  hints_total: number;
}

// ---- M5 계정 ----

export interface Me {
  user: { id: number; kind: "guest" | "member"; display_name: string; email: string | null };
  login: { google: boolean };
}

export interface SubmissionRecord {
  id: number;
  created_at: string;
  passed: boolean;
  stars: number;
  status: ExecStatus;
  code: string;
  /** 예측 스테이지에서 고른 번호(M20). 그 밖에는 null */
  choice?: number | null;
}

/** 예측 스테이지 답 결과(M20). 틀리면 output·explain이 null이다 */
export interface AnswerResult {
  correct: boolean;
  stars: number;
  first_try: boolean;
  output: string | null;
  explain: string | null;
  hints_opened: number;
  progress: { cleared: boolean; best_stars: number };
  next_stage_id: string | null;
  next_new_chapter: boolean;
  submission_id: number;
  area: Area;
}

// ---- M15 던전 ----

export interface FloorSummary {
  id: string;
  number: number;
  title: string;
  intro: string;
  recommended_chapter: number;
  rooms_total: number;
  rooms_cleared: number;
  rooms_perfect: number;
  boss_defeated: boolean;
  conquered: boolean;
}

export interface DungeonResponse {
  summary: DungeonSummary;
  floors: FloorSummary[];
}

export interface RoomSummary {
  id: string;
  title: string;
  type: string;
  goal: string;
  is_boss: boolean;
  state: StageState;
  perfect: boolean;
}

export interface FloorDetail {
  id: string;
  number: number;
  title: string;
  intro: string;
  recommended_chapter: number;
  rooms: RoomSummary[];
}
