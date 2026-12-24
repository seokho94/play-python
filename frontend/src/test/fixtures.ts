import type { AnswerResult, CheckResult, RunResult, StageDetail, SubmissionResult } from "../api/types";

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

export function stageDetail(overrides: Partial<StageDetail> = {}): StageDetail {
  return {
    id: "ch01-s01",
    chapter_id: "ch01",
    chapter_title: "새 유형",
    chapter_position: 1,
    stage_position: 1,
    type: "quiz",
    title: "시험",
    goal: "목표",
    concept: "개념",
    starter_code: "",
    draft_code: null,
    checks: [],
    hints_total: 1,
    hints_opened: [],
    grid: null,
    progress: { cleared: false, best_stars: 0, hints_opened: 0 },
    next_stage_id: "ch01-s02",
    next_new_chapter: false,
    area: "school",
    is_boss: false,
    hidden_maps: 0,
    time_limit_sec: 2,
    large_cases: 0,
    efficiency: false,
    choices: null,
    ...overrides,
  };
}

/** 예측 스테이지(M20) 견본: 백엔드 tests/test_stage_types.py의 PREDICT와 같다 */
export function predictStage(overrides: Partial<StageDetail> = {}): StageDetail {
  return stageDetail({
    type: "predict",
    title: "몇 번 외치나",
    goal: "코드를 실행하면 무엇이 출력될지 골라라.",
    starter_code: 'for i in range(1, 4):\n    print("야호", i)\n',
    choices: ["야호 1\n야호 2\n야호 3\n", "야호 1\n야호 2\n야호 3\n야호 4\n", "야호 0\n야호 1\n야호 2\n"],
    ...overrides,
  });
}

export function answerResult(overrides: Partial<AnswerResult> = {}): AnswerResult {
  return {
    correct: true,
    stars: 3,
    first_try: true,
    output: "야호 1\n야호 2\n야호 3\n",
    explain: "끝 값 4는 포함하지 않으므로 `i`는 1, 2, 3이다.",
    hints_opened: 0,
    progress: { cleared: true, best_stars: 3 },
    next_stage_id: "ch01-s02",
    next_new_chapter: false,
    submission_id: 1,
    area: "school",
    ...overrides,
  };
}
