export function timeToSeconds(timeStr: string): number {
  const parts = timeStr.split(":").map(Number);
  if (parts.length === 2) {
    return parts[0] * 60 + parts[1];
  } else if (parts.length === 3) {
    return parts[0] * 3600 + parts[1] * 60 + parts[2];
  }
  return 0;
}

export function seekVideo(seconds: number) {
  const iframe = document.getElementById("yt-player") as HTMLIFrameElement;
  if (iframe && iframe.contentWindow) {
    iframe.contentWindow.postMessage(
      JSON.stringify({
        event: "command",
        func: "seekTo",
        args: [seconds, true],
      }),
      "*"
    );
  }
}

const PLAYER_ID = "yt-player";
/** Messages from the embed are only trusted from YouTube itself. */
const YOUTUBE_ORIGIN = /^https:\/\/www\.youtube(-nocookie)?\.com$/;

function playerFrame(): HTMLIFrameElement | null {
  return document.getElementById(PLAYER_ID) as HTMLIFrameElement | null;
}

function command(func: string, args: unknown[] = []) {
  playerFrame()?.contentWindow?.postMessage(JSON.stringify({ event: "command", func, args }), "*");
}

/** Jump the lesson's video to `seconds` and play from there, bringing it into view. */
export function playFrom(seconds: number) {
  seekVideo(seconds);
  command("playVideo");
  const frame = playerFrame();
  if (!frame) return;
  const r = frame.getBoundingClientRect();
  if (r.top < 0 || r.bottom > window.innerHeight) {
    const reduce =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    frame.scrollIntoView?.({ block: "start", behavior: reduce ? "auto" : "smooth" });
  }
}

/** Asks the embed (YouTube's postMessage API, `enablejsapi=1`) to report its state. */
export function startListening(frame: HTMLIFrameElement) {
  frame.contentWindow?.postMessage(
    JSON.stringify({ event: "listening", id: PLAYER_ID, channel: "widget" }),
    "*"
  );
}

/**
 * The player's position (seconds) in a message from the embed, or null when `event` isn't
 * a YouTube state report from `frame`.
 */
export function reportedTime(event: MessageEvent, frame: HTMLIFrameElement): number | null {
  if (event.source !== frame.contentWindow || !YOUTUBE_ORIGIN.test(event.origin)) return null;
  let data: unknown = event.data;
  if (typeof data === "string") {
    try {
      data = JSON.parse(data);
    } catch {
      return null;
    }
  }
  if (!data || typeof data !== "object") return null;
  const info = (data as { info?: unknown }).info;
  if (!info || typeof info !== "object") return null;
  const time = (info as { currentTime?: unknown }).currentTime;
  return typeof time === "number" && Number.isFinite(time) && time >= 0 ? time : null;
}
