import axios, { CanceledError, type AxiosRequestConfig } from "axios";
import api from "./api";
import type { Course } from "../types";

export const IMPORT_POLL_INTERVAL_MS = 2000;
export const IMPORT_TIMEOUT_MS = 10 * 60 * 1000;
export const IMPORT_FAILED_MESSAGE =
  "We couldn't import that playlist. Check the link is public and try again.";

const wait = (ms: number, signal?: AbortSignal | null) =>
  new Promise<void>((resolve, reject) => {
    if (signal?.aborted) return reject(new CanceledError());
    const timer = setTimeout(resolve, ms);
    signal?.addEventListener(
      "abort",
      () => {
        clearTimeout(timer);
        reject(new CanceledError());
      },
      { once: true }
    );
  });

/** Poll a background playlist import until the course is ready. */
const waitForImport = async (courseId: number, config?: AxiosRequestConfig): Promise<Course> => {
  const signal = config?.signal as AbortSignal | undefined;
  const deadline = Date.now() + IMPORT_TIMEOUT_MS;
  while (Date.now() < deadline) {
    await wait(IMPORT_POLL_INTERVAL_MS, signal);
    try {
      const { data } = await api.get<Course>(`/api/courses/${courseId}`, { signal });
      if (data.import_status !== "processing") return data;
    } catch (err) {
      // A failed import deletes its placeholder course.
      if (axios.isAxiosError(err) && err.response?.status === 404) {
        throw new Error(IMPORT_FAILED_MESSAGE);
      }
      throw err;
    }
  }
  throw new Error("Importing this playlist is taking too long. Please try again later.");
};

export const uploadService = {
  /** Start a playlist import and resolve with the course once it is ready. */
  extractPlaylist: async (youtubeUrl: string, config?: AxiosRequestConfig): Promise<Course> => {
    const { data } = await api.post<Course>(
      "/api/playlists/extract",
      {
        youtube_url: youtubeUrl,
      },
      config
    );
    if (data.import_status === "processing") {
      return waitForImport(data.id, config);
    }
    return data;
  },

  getMyUploads: async (): Promise<Course[]> => {
    const { data } = await api.get<Course[]>("/api/playlists/user/my-uploads");
    return data;
  },
};
