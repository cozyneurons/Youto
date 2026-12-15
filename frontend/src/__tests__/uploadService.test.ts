import { AxiosError, AxiosHeaders } from "axios";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import api from "../services/api";
import { IMPORT_POLL_INTERVAL_MS, uploadService } from "../services/uploadService";

const pending = { id: 7, title: "Importing playlist…", import_status: "processing" };
const ready = { id: 7, title: "Demo", import_status: "ready", lessons: [{ id: 1 }] };

const notFound = () =>
  new AxiosError("Not Found", "ERR_BAD_REQUEST", undefined, undefined, {
    status: 404,
    statusText: "Not Found",
    data: { detail: "Course not found" },
    headers: {},
    config: { headers: new AxiosHeaders() },
  });

describe("uploadService.extractPlaylist", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("returns at once when the course is already ready (cache hit)", async () => {
    vi.spyOn(api, "post").mockResolvedValue({ data: ready });
    const get = vi.spyOn(api, "get");
    await expect(uploadService.extractPlaylist("https://yt/list")).resolves.toEqual(ready);
    expect(get).not.toHaveBeenCalled();
  });

  it("polls the course until the background import is ready", async () => {
    vi.spyOn(api, "post").mockResolvedValue({ data: pending });
    const get = vi
      .spyOn(api, "get")
      .mockResolvedValueOnce({ data: pending })
      .mockResolvedValueOnce({ data: ready });

    const result = uploadService.extractPlaylist("https://yt/list");
    await vi.advanceTimersByTimeAsync(IMPORT_POLL_INTERVAL_MS * 2);

    await expect(result).resolves.toEqual(ready);
    expect(get).toHaveBeenCalledTimes(2);
    expect(get.mock.calls[0][0]).toBe("/api/courses/7");
  });

  it("reports a friendly error when the import fails", async () => {
    vi.spyOn(api, "post").mockResolvedValue({ data: pending });
    vi.spyOn(api, "get").mockRejectedValue(notFound());

    const result = uploadService.extractPlaylist("https://yt/list");
    const assertion = expect(result).rejects.toThrow(/couldn't import/);
    await vi.advanceTimersByTimeAsync(IMPORT_POLL_INTERVAL_MS);
    await assertion;
  });

  it("stops polling when aborted", async () => {
    vi.spyOn(api, "post").mockResolvedValue({ data: pending });
    const get = vi.spyOn(api, "get");
    const controller = new AbortController();

    const result = uploadService.extractPlaylist("https://yt/list", {
      signal: controller.signal,
    });
    const assertion = expect(result).rejects.toMatchObject({ code: "ERR_CANCELED" });
    await vi.advanceTimersByTimeAsync(10);
    controller.abort();
    await assertion;
    expect(get).not.toHaveBeenCalled();
  });
});
