import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

// jsdom has no canvas or matchMedia; the ink field only needs these no-op versions.
const noopCtx = new Proxy(
  {},
  { get: (_t, prop) => (prop === "canvas" ? undefined : () => undefined), set: () => true },
);
Object.defineProperty(HTMLCanvasElement.prototype, "getContext", { value: () => noopCtx });
if (!window.matchMedia) {
  Object.defineProperty(window, "matchMedia", {
    value: (query: string) => ({ matches: false, media: query, addListener: () => undefined, removeListener: () => undefined, addEventListener: () => undefined, removeEventListener: () => undefined, dispatchEvent: () => false, onchange: null }),
  });
}
vi.stubGlobal("requestAnimationFrame", (cb: FrameRequestCallback) => setTimeout(() => cb(performance.now()), 16) as unknown as number);
vi.stubGlobal("cancelAnimationFrame", (id: number) => clearTimeout(id));

afterEach(() => {
  cleanup();
  localStorage.clear();
});
