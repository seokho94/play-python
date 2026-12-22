// 버튼 컴포넌트(M9)와 "<button>은 Button.tsx에만" 규칙
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";
import { Button, ButtonLink } from "./Button";

const sources = import.meta.glob(["../**/*.tsx", "!../**/*.test.tsx"], {
  query: "?raw",
  import: "default",
  eager: true,
}) as Record<string, string>;

describe("Button", () => {
  it("변형·크기·단축키를 그리고 클릭을 전달한다", () => {
    const onClick = vi.fn();
    render(
      <Button variant="primary" size="lg" icon="play" kbd="Ctrl+Enter" onClick={onClick}>
        실행
      </Button>,
    );
    const button = screen.getByRole("button", { name: /실행/ });
    expect(button.getAttribute("type")).toBe("button");
    expect(button.className).toBe("btn primary lg");
    expect(screen.getByText("Ctrl+Enter").className).toBe("kbd");
    fireEvent.click(button);
    expect(onClick).toHaveBeenCalledOnce();
  });

  it("aria 속성과 추가 클래스를 넘긴다", () => {
    render(
      <Button role="tab" aria-selected className="tab active">
        출력
      </Button>,
    );
    const tab = screen.getByRole("tab", { name: "출력" });
    expect(tab.className).toBe("btn secondary md tab active");
  });

  it("ButtonLink는 버튼 모양 링크다", () => {
    render(
      <MemoryRouter>
        <ButtonLink variant="primary" to="/stages/ch01-s01" iconEnd="arrow">
          시작
        </ButtonLink>
      </MemoryRouter>,
    );
    const link = screen.getByRole("link", { name: "시작" });
    expect(link.getAttribute("href")).toBe("/stages/ch01-s01");
    expect(link.className).toBe("btn primary md");
  });
});

describe("버튼은 컴포넌트로만", () => {
  it("검사할 파일이 있다", () => {
    expect(Object.keys(sources).length).toBeGreaterThan(10);
  });

  it.each(Object.keys(sources).filter((path) => !path.endsWith("/Button.tsx")))("%s", (path) => {
    const source = sources[path];
    expect(source).not.toMatch(/<button[\s>]/);
    expect(source).not.toMatch(/className=["{][^"}]*\bbutton\b/);
  });
});
