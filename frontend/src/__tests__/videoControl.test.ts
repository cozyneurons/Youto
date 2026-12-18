import { describe, expect, it } from "vitest";
import { reportedTime } from "../utils/videoControl";

function frameWithWindow() {
  const frame = document.createElement("iframe");
  document.body.appendChild(frame);
  return frame;
}

function message(data: unknown, origin: string, source: Window | null) {
  return new MessageEvent("message", { data, origin, source });
}

describe("reportedTime", () => {
  it("reads the time from the embedded YouTube player's state reports", () => {
    const frame = frameWithWindow();
    const source = frame.contentWindow;
    const json = JSON.stringify({ event: "infoDelivery", info: { currentTime: 95.4 } });
    expect(reportedTime(message(json, "https://www.youtube.com", source), frame)).toBe(95.4);
    expect(
      reportedTime(
        message(
          { event: "infoDelivery", info: { currentTime: 3 } },
          "https://www.youtube-nocookie.com",
          source
        ),
        frame
      )
    ).toBe(3);
  });

  it("ignores other senders and other messages", () => {
    const frame = frameWithWindow();
    const source = frame.contentWindow;
    const json = JSON.stringify({ event: "infoDelivery", info: { currentTime: 95 } });
    expect(reportedTime(message(json, "https://evil.example", source), frame)).toBeNull();
    expect(reportedTime(message(json, "https://www.youtube.com", window), frame)).toBeNull();
    expect(reportedTime(message("not json", "https://www.youtube.com", source), frame)).toBeNull();
    expect(
      reportedTime(
        message(JSON.stringify({ event: "onReady" }), "https://www.youtube.com", source),
        frame
      )
    ).toBeNull();
    expect(
      reportedTime(
        message(JSON.stringify({ info: { currentTime: -1 } }), "https://www.youtube.com", source),
        frame
      )
    ).toBeNull();
  });
});
