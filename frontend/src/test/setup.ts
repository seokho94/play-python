import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// vitest globals를 켜지 않았으므로 화면 정리를 직접 등록한다
afterEach(() => cleanup());

// jsdom은 Canvas를 구현하지 않아 getContext 호출마다 오류를 출력한다. 그리기는 시험하지 않는다
HTMLCanvasElement.prototype.getContext = (() => null) as typeof HTMLCanvasElement.prototype.getContext;
