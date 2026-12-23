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

export interface ChaptersResponse {
  user: { display_name: string };
  total_stars: number;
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
  kind: "output" | "function" | "variable" | "code" | "game";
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
}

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

export interface SubmissionResult {
  passed: boolean;
  stars: number;
  status: ExecStatus;
  stdout: string;
  stdout_truncated: boolean;
  stderr: string;
  checks: CheckResult[];
  error: ExecError | null;
  error_guide: ErrorGuide | null;
  events: GameEvent[] | null;
  game: GameSummary | null;
  duration_ms: number;
  progress: { cleared: boolean; best_stars: number };
  next_stage_id: string | null;
  submission_id: number;
  hints_opened: number;
}

/** 실행 결과(M8): 판정 없이 관찰값만 */
export interface RunResult {
  status: ExecStatus;
  stdout: string;
  stdout_truncated: boolean;
  stderr: string;
  error: ExecError | null;
  error_guide: ErrorGuide | null;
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
}
