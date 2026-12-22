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
}

export interface PublicCheck {
  id: string;
  kind: "output" | "function" | "variable" | "code";
  bonus: boolean;
  expected?: string;
  name?: string;
  cases?: PublicCase[];
  hidden_count?: number;
  require?: string[];
  forbid?: string[];
  max_lines?: number | null;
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
  duration_ms: number;
  progress: { cleared: boolean; best_stars: number };
  next_stage_id: string | null;
  submission_id: number;
  hints_opened: number;
}

export interface HintsResponse {
  hints_opened: string[];
  hints_total: number;
}
