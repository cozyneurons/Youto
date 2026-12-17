import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import NotesPanel from "../components/video/NotesPanel";
import { notesService } from "../services/notesService";
import { courseService } from "../services/courseService";
import { useAgentStore } from "../store/agentStore";
import { NOTES_AUTOSAVE_DELAY_MS } from "../utils/constants";

// TipTap is not under test here: a textarea stands in for the editor.
vi.mock("../components/video/RichTextEditor", () => ({
  default: ({ value, onChange }: { value: string; onChange: (v: string) => void }) => (
    <textarea aria-label="notes" value={value} onChange={(e) => onChange(e.target.value)} />
  ),
}));

const flush = () => act(async () => {});

describe("NotesPanel", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("never autosaves when the notes failed to load", async () => {
    vi.spyOn(notesService, "getNotes").mockRejectedValue(new Error("503"));
    const save = vi.spyOn(notesService, "saveNotes").mockResolvedValue();

    render(<NotesPanel lessonId={1} />);
    await flush();

    expect(screen.getByRole("alert")).toHaveTextContent("Couldn't load your notes");
    expect(screen.queryByLabelText("notes")).not.toBeInTheDocument();
    await act(() => vi.advanceTimersByTimeAsync(NOTES_AUTOSAVE_DELAY_MS * 2));
    expect(save).not.toHaveBeenCalled();
  });

  it("loads the notes again on Retry", async () => {
    vi.spyOn(notesService, "getNotes")
      .mockRejectedValueOnce(new Error("503"))
      .mockResolvedValueOnce("my notes");

    render(<NotesPanel lessonId={1} />);
    await flush();
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    await flush();

    expect(screen.getByLabelText("notes")).toHaveValue("my notes");
  });

  it("reports a failed save and retries it with the latest text", async () => {
    vi.spyOn(notesService, "getNotes").mockResolvedValue("old");
    const save = vi
      .spyOn(notesService, "saveNotes")
      .mockRejectedValueOnce(new Error("500"))
      .mockResolvedValueOnce();

    render(<NotesPanel lessonId={1} />);
    await flush();
    fireEvent.change(screen.getByLabelText("notes"), { target: { value: "new text" } });
    await act(() => vi.advanceTimersByTimeAsync(NOTES_AUTOSAVE_DELAY_MS));

    expect(save).toHaveBeenCalledWith(1, "new text");
    const retry = screen.getByRole("button", { name: /Save failed/ });

    fireEvent.click(retry);
    await flush();

    expect(save).toHaveBeenCalledTimes(2);
    expect(save).toHaveBeenLastCalledWith(1, "new text");
    expect(screen.getByText("✓ Saved")).toBeInTheDocument();
  });

  it("saves a pending edit when the panel unmounts", async () => {
    vi.spyOn(notesService, "getNotes").mockResolvedValue("old");
    const save = vi.spyOn(notesService, "saveNotes").mockResolvedValue();

    const view = render(<NotesPanel lessonId={4} />);
    await flush();
    fireEvent.change(screen.getByLabelText("notes"), { target: { value: "unsaved edit" } });
    view.unmount();

    expect(save).toHaveBeenCalledWith(4, "unsaved edit");
    await act(() => vi.advanceTimersByTimeAsync(NOTES_AUTOSAVE_DELAY_MS * 2));
    expect(save).toHaveBeenCalledTimes(1);
  });

  it("sends the AI mascot to the Generate button while it writes the summary", async () => {
    vi.spyOn(notesService, "getNotes").mockResolvedValue("");
    let finish: (v: { summary: string }) => void = () => {};
    vi.spyOn(courseService, "generateSummary").mockReturnValue(
      new Promise((resolve) => {
        finish = resolve;
      })
    );
    render(<NotesPanel lessonId={3} />);
    await flush();
    fireEvent.click(screen.getByRole("button", { name: "Summary" }));
    const button = screen.getByRole("button", { name: "Generate AI Summary" });
    fireEvent.click(button);

    // Compare the element by identity: a deep match would walk React's internals.
    expect(useAgentStore.getState().target).toBe(button);
    expect(useAgentStore.getState().mood).toBe("thinking");
    await act(async () => finish({ summary: "The gist." }));
    expect(screen.getByText("The gist.")).toBeInTheDocument();
    expect(useAgentStore.getState().mood).toBe("happy");
  });

  it("opens the summary and writes it once when the mascot is asked to", async () => {
    vi.spyOn(notesService, "getNotes").mockResolvedValue("");
    const generate = vi
      .spyOn(courseService, "generateSummary")
      .mockResolvedValue({ summary: "Written by AI." });
    const done = vi.fn();
    render(<NotesPanel lessonId={4} summaryRequested onSummaryRequestDone={done} />);
    await flush();

    expect(done).toHaveBeenCalled();
    expect(generate).toHaveBeenCalledTimes(1);
    expect(screen.getByText("Written by AI.")).toBeInTheDocument();
  });

  it("waits for a flushed save before loading the notes again", async () => {
    let finishSave: () => void = () => {};
    const getNotes = vi.spyOn(notesService, "getNotes").mockResolvedValue("old");
    vi.spyOn(notesService, "saveNotes").mockReturnValue(
      new Promise<void>((resolve) => {
        finishSave = resolve;
      })
    );

    const first = render(<NotesPanel lessonId={9} />);
    await flush();
    fireEvent.change(screen.getByLabelText("notes"), { target: { value: "edit" } });
    first.unmount();

    getNotes.mockResolvedValue("edit");
    render(<NotesPanel lessonId={9} />);
    await flush();
    expect(getNotes).toHaveBeenCalledTimes(1);

    finishSave();
    await flush();
    expect(getNotes).toHaveBeenCalledTimes(2);
    expect(screen.getByLabelText("notes")).toHaveValue("edit");
  });
});
