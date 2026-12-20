import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ApiError, tokenStore } from "../services/api";

afterEach(() => vi.unstubAllGlobals());

describe("api client", () => {
  it("sends the stored bearer token", async () => {
    tokenStore.set("abc123");
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify([]), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    await api.listProjects();

    const headers = new Headers(fetchMock.mock.calls[0][1].headers);
    expect(headers.get("Authorization")).toBe("Bearer abc123");
  });

  it("maps server errors to ApiError with the server message", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: "Invalid email or password" }), { status: 401 })));
    await expect(api.login("a@b.co", "wrongpass1")).rejects.toMatchObject({ status: 401, message: "Invalid email or password" });
  });

  it("turns network failures into a friendly ApiError", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    const err = await api.listProjects().catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBe(0);
  });
});
