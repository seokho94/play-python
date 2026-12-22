import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  server: {
    // 개발 서버는 127.0.0.1에만 연다(NFR-13)
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["src/test/setup.ts"],
    // 기본값은 CSS를 빈 문자열로 바꾼다. 토큰 대비·색 값 검사가 CSS 원문을 읽어야 한다
    css: true,
  },
});
