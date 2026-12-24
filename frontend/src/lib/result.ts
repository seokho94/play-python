import type {
  AnswerResult,
  CheckResult,
  ExecError,
  ExecStatus,
  PublicCheck,
  RunResult,
  SubmissionResult,
} from "../api/types";

export type ResultTab = "output" | "judge" | "error";

/** 마지막 동작의 결과(M8). attempt는 동작마다 늘어나 결과 영역·게임 화면을 새로 만든다 */
export type Outcome =
  | { kind: "run"; attempt: number; result: RunResult }
  | { kind: "submit"; attempt: number; result: SubmissionResult };

/** 실패한 조건을 앞에, 통과한 조건을 뒤에 둔다. 같은 그룹 안 순서는 유지한다. */
export function sortChecks(checks: CheckResult[]): CheckResult[] {
  return [...checks.filter((c) => !c.passed), ...checks.filter((c) => c.passed)];
}

export function hasError(result: { error: ExecError | null; status: ExecStatus }): boolean {
  return result.error !== null || result.status !== "ok";
}

/** 에러가 있으면 에러 탭, 아니면 실행은 출력 탭, 제출은 판정 탭 */
export function pickTab(result: RunResult | SubmissionResult, kind: Outcome["kind"] = "submit"): ResultTab {
  if (hasError(result)) return "error";
  return kind === "run" ? "output" : "judge";
}

export interface StarCondition {
  label: string;
  ok: boolean;
}

/** 성공 창의 별 조건 세 줄(M2 정의서 5.11절). */
export function starConditions(result: SubmissionResult): StarCondition[] {
  const bonus = result.checks.filter((c) => c.bonus);
  return [
    { label: "통과", ok: result.passed },
    { label: "힌트 없이", ok: result.hints_opened === 0 },
    bonus.length === 0
      ? { label: "보너스 조건 없음", ok: true }
      : { label: `보너스: ${bonus.map((c) => c.message).join(", ")}`, ok: bonus.every((c) => c.passed) },
  ];
}

/** 예측 스테이지 성공 창의 조건 세 줄(M20, L4): 맞힘, 힌트 없이, 첫 답에 맞힘 */
export function predictConditions(result: AnswerResult): StarCondition[] {
  return [
    { label: "맞힘", ok: result.correct },
    { label: "힌트 없이", ok: result.hints_opened === 0 },
    { label: "첫 답에 맞힘", ok: result.first_try },
  ];
}

/** 값을 Python 표기로 보여준다(None, True, 'abc'). */
export function formatValue(value: unknown): string {
  if (value === null || value === undefined) return "None";
  if (value === true) return "True";
  if (value === false) return "False";
  if (typeof value === "string") return `'${value.replace(/\\/g, "\\\\").replace(/'/g, "\\'")}'`;
  if (typeof value === "number") return String(value);
  if (Array.isArray(value)) return `[${value.map(formatValue).join(", ")}]`;
  if (typeof value === "object") {
    const entries = Object.entries(value as Record<string, unknown>).map(
      ([k, v]) => `${formatValue(k)}: ${formatValue(v)}`,
    );
    return `{${entries.join(", ")}}`;
  }
  return String(value);
}

/** 함수 호출 모양: double(2), f(1, x=3) */
export function formatCall(name: string, args: unknown[], kwargs: Record<string, unknown>): string {
  const parts = [
    ...args.map(formatValue),
    ...Object.entries(kwargs).map(([k, v]) => `${k}=${formatValue(v)}`),
  ];
  return `${name}(${parts.join(", ")})`;
}

interface CaseLike {
  args: unknown[];
  kwargs: Record<string, unknown>;
  args_repr?: string;
}

/** 케이스 호출 모양. 서버의 Python 표기가 있으면 그것을 쓴다(M11) */
export function caseCall(name: string, c: CaseLike): string {
  return c.args_repr !== undefined ? `${name}(${c.args_repr})` : formatCall(name, c.args, c.kwargs);
}

/** 값 표시. 서버의 Python 표기가 있으면 그것을 쓴다(M11) */
export function showValue(repr: string | null | undefined, value: unknown): string {
  return repr ?? formatValue(value);
}

/** 함수 스테이지 빈 출력 안내에 쓸 예시: 첫 함수 테스트의 첫 공개 케이스(M11) */
export function callExample(checks: PublicCheck[]): string | null {
  for (const check of checks) {
    const first = check.kind === "function" ? check.cases?.[0] : undefined;
    if (first && check.name) return `print(${caseCall(check.name, first)})`;
  }
  return null;
}

export const SUBMIT_NEED_RUN = "실행한 뒤 제출할 수 있다";
export const SUBMIT_CODE_CHANGED = "코드가 바뀌었다. 다시 실행한다";

/** 제출은 지금 코드로 실행한 뒤에만 할 수 있다(M9, FR-PLY-12) */
export function submitBlock(lastRunCode: string | null, code: string): string | null {
  if (lastRunCode === null) return SUBMIT_NEED_RUN;
  if (lastRunCode !== code) return SUBMIT_CODE_CHANGED;
  return null;
}
