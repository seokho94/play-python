import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, api, errorMessage, googleLoginUrl } from "./client";

function mockFetch(impl: () => Promise<Response>) {
  vi.stubGlobal("fetch", vi.fn(impl));
}

describe("api client", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("204 응답은 본문 없이 끝난다(M5 로그아웃)", async () => {
    mockFetch(async () => new Response(null, { status: 204 }));
    await expect(api.logout()).resolves.toBeUndefined();
  });

  it("Google 로그인 주소는 돌아올 경로를 인코딩한다(M5)", () => {
    expect(googleLoginUrl("/stages/ch01-s01?x=1")).toBe("/api/auth/google/login?next=%2Fstages%2Fch01-s01%3Fx%3D1");
  });

  it("성공 응답을 JSON으로 돌려준다", async () => {
    mockFetch(async () => new Response(JSON.stringify({ status: "ok" }), { status: 200 }));
    await expect(api.chapters()).resolves.toEqual({ status: "ok" });
  });

  it("오류 응답의 detail을 ApiError로 바꾼다", async () => {
    mockFetch(async () => new Response(JSON.stringify({ detail: "잠긴 스테이지다" }), { status: 403 }));
    const error = await api.stage("ch01-s02").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).status).toBe(403);
    expect(errorMessage(error)).toBe("잠긴 스테이지다");
  });

  it("422 detail 목록은 형식 오류 문구로 바꾼다", async () => {
    mockFetch(async () => new Response(JSON.stringify({ detail: [{ loc: ["body"] }] }), { status: 422 }));
    const error = await api.submit("s", "").catch((e: unknown) => e);
    expect(errorMessage(error)).toBe("요청 형식이 맞지 않다");
  });

  it("네트워크 오류는 연결 실패 문구", async () => {
    mockFetch(async () => {
      throw new TypeError("Failed to fetch");
    });
    const error = await api.chapters().catch((e: unknown) => e);
    expect(errorMessage(error)).toBe("서버에 연결하지 못했다");
  });

  it("요청 본문과 메서드를 보낸다", async () => {
    const fetchMock = vi.fn(async () => new Response(JSON.stringify({ saved_at: "t" }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    await api.saveDraft("ch01-s01", "print(1)", true);
    expect(fetchMock).toHaveBeenCalledWith("/api/stages/ch01-s01/draft", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code: "print(1)" }),
      keepalive: true,
    });
  });
});
