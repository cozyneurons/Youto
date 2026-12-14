import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { renderRichTextWithTimestamps } from "../utils/timestampParser";
import * as videoControl from "../utils/videoControl";

describe("renderRichTextWithTimestamps", () => {
  it("returns null for empty input", () => {
    expect(renderRichTextWithTimestamps(null)).toBeNull();
    expect(renderRichTextWithTimestamps("")).toBeNull();
  });

  it("converts timestamps inside HTML into clickable seek buttons", () => {
    const seekSpy = vi.spyOn(videoControl, "seekVideo").mockImplementation(() => {});

    render(<div>{renderRichTextWithTimestamps("<p>Key insight at 01:23 in lecture</p>")}</div>);

    const btn = screen.getByRole("button", { name: "01:23" });
    expect(btn).toBeInTheDocument();
    fireEvent.click(btn);
    expect(seekSpy).toHaveBeenCalledWith(83);

    seekSpy.mockRestore();
  });

  it("sanitizes unsafe script tags before rendering", () => {
    const { container } = render(
      <div>{renderRichTextWithTimestamps("<p>Safe</p><script>window.pwned = true</script>")}</div>
    );
    expect(container.querySelector("script")).toBeNull();
    expect(screen.getByText("Safe")).toBeInTheDocument();
  });
});
