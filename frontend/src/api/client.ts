import type {
  ChapterDetail,
  ChaptersResponse,
  HintsResponse,
  RunResult,
  StageDetail,
  SubmissionResult,
} from "./types";

export class ApiError extends Error {
  readonly status: number;
  readonly detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.status = status;
    this.detail = detail;
  }
}

const NETWORK_MESSAGE = "서버에 연결하지 못했다";

async function request<T>(
  method: string,
  path: string,
  body?: unknown,
  options: { keepalive?: boolean } = {},
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
      keepalive: options.keepalive,
    });
  } catch {
    throw new ApiError(0, NETWORK_MESSAGE);
  }
  if (!response.ok) {
    throw new ApiError(response.status, await readDetail(response));
  }
  return (await response.json()) as T;
}

async function readDetail(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as { detail?: unknown };
    if (typeof data.detail === "string") return data.detail;
    if (data.detail !== undefined) return "요청 형식이 맞지 않다";
  } catch {
    // 본문이 JSON이 아니면 상태 문구를 쓴다
  }
  return `요청이 실패했다(${response.status})`;
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.detail;
  return NETWORK_MESSAGE;
}

export const api = {
  chapters: () => request<ChaptersResponse>("GET", "/chapters"),
  chapter: (chapterId: string) => request<ChapterDetail>("GET", `/chapters/${chapterId}`),
  stage: (stageId: string) => request<StageDetail>("GET", `/stages/${stageId}`),
  saveDraft: (stageId: string, code: string, keepalive = false) =>
    request<{ saved_at: string }>("PUT", `/stages/${stageId}/draft`, { code }, { keepalive }),
  run: (stageId: string, code: string) => request<RunResult>("POST", `/stages/${stageId}/runs`, { code }),
  submit: (stageId: string, code: string) =>
    request<SubmissionResult>("POST", `/stages/${stageId}/submissions`, { code }),
  nextHint: (stageId: string) => request<HintsResponse>("POST", `/stages/${stageId}/hints/next`),
};
