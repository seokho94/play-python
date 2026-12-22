import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// vitest globals를 켜지 않았으므로 화면 정리를 직접 등록한다
afterEach(() => cleanup());
