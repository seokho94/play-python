import type { CheckResult, RunResult, SubmissionResult } from "../api/types";

export function check(overrides: Partial<CheckResult> = {}): CheckResult {
  return {
    id: "out",
    kind: "output",
    passed: true,
    bonus: false,
    message: "출력이 같다",
    expected: null,
    cases: null,
    ...overrides,
  };
}

export function result(overrides: Partial<SubmissionResult> = {}): SubmissionResult {
  return {
    passed: true,
    stars: 3,
    status: "ok",
    stdout: "1\n",
    stdout_truncated: false,
    stderr: "",
    checks: [check()],
    error: null,
    error_guide: null,
    events: null,
    game: null,
    duration_ms: 60,
    progress: { cleared: true, best_stars: 3 },
    next_stage_id: "ch01-s02",
    next_new_chapter: false,
    submission_id: 1,
    hints_opened: 0,
    area: "school",
    is_boss: false,
    floor: null,
    ...overrides,
  };
}

export function runResult(overrides: Partial<RunResult> = {}): RunResult {
  return {
    status: "ok",
    stdout: "1\n",
    stdout_truncated: false,
    stderr: "",
    error: null,
    error_guide: null,
    events: null,
    game: null,
    duration_ms: 60,
    ...overrides,
  };
}
