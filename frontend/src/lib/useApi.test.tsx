// 화면 데이터 불러오기 훅(M18 R-01)
import { act, renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ApiError } from "../api/client";
import { useApi } from "./useApi";

describe("useApi", () => {
  it("불러온 값을 돌려준다", async () => {
    const { result } = renderHook(() => useApi(() => Promise.resolve(42), []));
    expect(result.current.data).toBeNull();
    await waitFor(() => expect(result.current.data).toBe(42));
    expect(result.current.error).toBeNull();
  });

  it("실패하면 서버 문구를 돌려주고 reload로 다시 읽는다", async () => {
    const fetcher = vi
      .fn<() => Promise<string>>()
      .mockRejectedValueOnce(new ApiError(404, "없는 챕터다"))
      .mockResolvedValueOnce("ok");
    const { result } = renderHook(() => useApi(fetcher, []));
    await waitFor(() => expect(result.current.error).toBe("없는 챕터다"));
    act(() => result.current.reload());
    expect(result.current.error).toBeNull();
    await waitFor(() => expect(result.current.data).toBe("ok"));
    expect(fetcher).toHaveBeenCalledTimes(2);
  });

  it("deps가 바뀌면 늦게 온 이전 응답을 버린다", async () => {
    let resolveFirst: (v: string) => void = () => {};
    const first = new Promise<string>((r) => (resolveFirst = r));
    const { result, rerender } = renderHook(({ id }) => useApi(() => (id === 1 ? first : Promise.resolve("둘")), [id]), {
      initialProps: { id: 1 },
    });
    rerender({ id: 2 });
    await waitFor(() => expect(result.current.data).toBe("둘"));
    await act(async () => resolveFirst("하나"));
    expect(result.current.data).toBe("둘");
  });
});
