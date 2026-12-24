// S03 조건 목록: 빈칸·고치기(M20)
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { stageDetail } from "../test/fixtures";
import { StagePage } from "./StagePage";

describe("StagePage 조건 목록", () => {
  afterEach(() => vi.restoreAllMocks());

  it("빈칸·고치기 조건 문구와 편집기 빈칸 표시", async () => {
    vi.spyOn(api, "submissions").mockResolvedValue({ submissions: [] });
    vi.spyOn(api, "stage").mockResolvedValue(
      stageDetail({
        starter_code: "for i in range(___):\n    print(i)\n",
        checks: [
          { id: "blank", kind: "blank", bonus: false },
          { id: "change", kind: "change", bonus: true, max_lines: 1 },
        ],
      }),
    );
    render(
      <MemoryRouter>
        <StagePage stageId="ch01-s01" />
      </MemoryRouter>,
    );
    expect(await screen.findByText(/만 채운다/)).toBeTruthy();
    expect(screen.getByText("보너스: 시작 코드에서 1줄까지만 바꾼다")).toBeTruthy();
    // 편집기는 다음 그리기 때 장식을 붙인다
    await waitFor(() => expect(document.querySelector(".cm-blank")?.textContent).toBe("___"));
  });
});
