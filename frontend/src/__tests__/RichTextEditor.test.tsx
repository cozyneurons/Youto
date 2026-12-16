import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import RichTextEditor from "../components/video/RichTextEditor";

describe("RichTextEditor", () => {
  it("renders saved rich text with marks and the toolbar", async () => {
    const { container } = render(
      <RichTextEditor
        value="<!--RICH--><p>hello <strong>bold</strong> <mark>marked</mark></p>"
        onChange={vi.fn()}
      />
    );

    await waitFor(() => expect(screen.getByText("bold").tagName).toBe("STRONG"));
    expect(screen.getByText("marked").tagName).toBe("MARK");
    expect(container.querySelector(".rich-text-content")).not.toBeNull();
    expect(screen.getByTitle("Bold (Ctrl+B)")).toBeInTheDocument();
  });

  it("migrates legacy plain text and reports it as rich text", async () => {
    const onChange = vi.fn();
    render(<RichTextEditor value={"line one\nline <two>"} onChange={onChange} />);

    await waitFor(() => expect(onChange).toHaveBeenCalled());
    expect(onChange.mock.lastCall?.[0]).toBe("<!--RICH--><p>line one</p><p>line &lt;two&gt;</p>");
  });
});
