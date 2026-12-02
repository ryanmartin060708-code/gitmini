import { afterEach, expect, it, vi } from "vitest";
import { request } from "./api";

afterEach(() => vi.unstubAllGlobals());

it("explains an empty proxy error when the backend is stopped", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(new Response("", { status: 500 })),
  );
  await expect(request("repositories", "0")).rejects.toThrow(
    "Cannot reach the gitmini backend",
  );
});

it("explains a failed network connection", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockRejectedValue(new TypeError("Failed to fetch")),
  );
  await expect(request("repositories", "0")).rejects.toThrow(
    "Start gitmini serve",
  );
});

it("preserves domain errors and unwraps successful results", async () => {
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(
      new Response(
        JSON.stringify({ error: { message: "Working tree is dirty" } }),
        { status: 409 },
      ),
    )
    .mockResolvedValueOnce(new Response(JSON.stringify({ result: ["main"] })));
  vi.stubGlobal("fetch", fetch);
  await expect(request("checkout", "0", { name: "main" })).rejects.toThrow(
    "Working tree is dirty",
  );
  await expect(request("branches", "0")).resolves.toEqual(["main"]);
});
