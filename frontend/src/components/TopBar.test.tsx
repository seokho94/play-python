// 상단 바 로그인·로그아웃(M5)
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { StrictMode } from "react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import type { ChaptersResponse, Me } from "../api/types";
import { SummaryProvider } from "./SummaryContext";
import { TopBar } from "./TopBar";

function chapters(name: string): ChaptersResponse {
  return {
    user: { display_name: name },
    total_stars: 12,
    dungeon: { rooms_total: 0, rooms_cleared: 0, bosses_total: 0, bosses_defeated: 0 },
    continue_stage_id: null,
    continue_stage_title: null,
    chapters: [],
  };
}

function guest(google: boolean): Me {
  return { user: { id: 1, kind: "guest", display_name: "게스트", email: null }, login: { google } };
}

const MEMBER: Me = {
  user: { id: 2, kind: "member", display_name: "루나", email: "luna@example.com" },
  login: { google: true },
};

async function renderBar(me: Me, path = "/stages/ch01-s02") {
  vi.spyOn(api, "me").mockResolvedValue(me);
  vi.spyOn(api, "chapters").mockResolvedValue(chapters(me.user.display_name));
  render(
    <MemoryRouter initialEntries={[path]}>
      <SummaryProvider>
        <TopBar />
      </SummaryProvider>
    </MemoryRouter>,
  );
  await screen.findByText("12");
}

describe("TopBar 계정(M5)", () => {
  afterEach(() => vi.restoreAllMocks());

  it("게스트 + Google 설정: 로그인 링크가 지금 주소로 돌아오게 한다", async () => {
    await renderBar(guest(true));
    const link = screen.getByRole("link", { name: "Google로 로그인" });
    expect(link.getAttribute("href")).toBe("/api/auth/google/login?next=%2Fstages%2Fch01-s02");
    expect(link.className).toBe("btn primary sm");
    expect(screen.queryByRole("button", { name: "로그아웃" })).toBeNull();
  });

  it("Google 설정이 없으면 로그인 링크가 없다", async () => {
    await renderBar(guest(false));
    expect(screen.getByText("게스트")).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Google로 로그인" })).toBeNull();
  });

  it("로그인 사용자는 이름과 로그아웃", async () => {
    const logout = vi.spyOn(api, "logout").mockResolvedValue(undefined);
    const assign = vi.fn();
    vi.stubGlobal("location", { ...window.location, assign });
    await renderBar(MEMBER);
    expect(screen.getByText("루나")).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Google로 로그인" })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "로그아웃" }));
    await waitFor(() => expect(assign).toHaveBeenCalledWith("/"));
    expect(logout).toHaveBeenCalledOnce();
    vi.unstubAllGlobals();
  });

  it("StrictMode에서도 사용자 확인 요청은 하나다(게스트가 둘 생기지 않게)", async () => {
    const meSpy = vi.spyOn(api, "me").mockResolvedValue(guest(false));
    vi.spyOn(api, "chapters").mockResolvedValue(chapters("게스트"));
    render(
      <StrictMode>
        <MemoryRouter>
          <SummaryProvider>
            <TopBar />
          </SummaryProvider>
        </MemoryRouter>
      </StrictMode>,
    );
    await screen.findByText("12");
    expect(meSpy).toHaveBeenCalledTimes(1);
  });

  it("사용자 확인 뒤에 챕터 요약을 읽는다", async () => {
    const order: string[] = [];
    vi.spyOn(api, "me").mockImplementation(async () => {
      order.push("me");
      return guest(false);
    });
    vi.spyOn(api, "chapters").mockImplementation(async () => {
      order.push("chapters");
      return chapters("게스트");
    });
    render(
      <MemoryRouter>
        <SummaryProvider>
          <TopBar />
        </SummaryProvider>
      </MemoryRouter>,
    );
    await screen.findByText("12");
    expect(order).toEqual(["me", "chapters"]);
  });
});
