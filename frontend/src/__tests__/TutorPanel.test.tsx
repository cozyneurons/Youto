import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("../utils/videoControl", () => ({ playFrom: vi.fn() }));

import TutorPanel from "../components/tutor/TutorPanel";
import { tutorService } from "../services/tutorService";
import { useAgentStore } from "../store/agentStore";
import { usePlayerStore } from "../store/playerStore";
import type { TutorMessage } from "../types";
import { playFrom } from "../utils/videoControl";

const flush = () => act(async () => {});

let nextId = 1;
function msg(role: TutorMessage["role"], content: string, extra: Partial<TutorMessage> = {}) {
  return {
    id: nextId++,
    role,
    content,
    at_seconds: null,
    grounded: role === "assistant" ? true : null,
    created_at: "2026-12-18T10:00:00",
    ...extra,
  } satisfies TutorMessage;
}

function input() {
  return screen.getByRole("textbox", { name: "Your question" });
}

describe("TutorPanel", () => {
  beforeEach(() => {
    usePlayerStore.setState({ currentTime: null });
  });
  afterEach(() => {
    vi.restoreAllMocks();
    vi.mocked(playFrom).mockClear();
    useAgentStore.getState().goHome();
  });

  it("shows the saved chat, with cited times that play the video from there", async () => {
    vi.spyOn(tutorService, "getChat").mockResolvedValue({
      messages: [
        msg("user", "What is chlorophyll?", { at_seconds: 95 }),
        msg("assistant", "It **captures light** [0:45].\n\n- Green [1:02:03]"),
      ],
      has_transcript: true,
    });
    render(<TutorPanel lessonId={3} onClose={() => {}} />);
    await flush();

    const log = screen.getByRole("log");
    expect(within(log).getByText("What is chlorophyll?")).toBeInTheDocument();
    expect(within(log).getByText("captures light").tagName).toBe("STRONG");

    fireEvent.click(screen.getByRole("button", { name: "Play the video from 0:45" }));
    expect(playFrom).toHaveBeenCalledWith(45);
    fireEvent.click(screen.getByRole("button", { name: "Play the video from 1:02:03" }));
    expect(playFrom).toHaveBeenCalledWith(3723);
    // The moment the question was about plays too.
    fireEvent.click(screen.getByRole("button", { name: "Play the video from 1:35" }));
    expect(playFrom).toHaveBeenCalledWith(95);
  });

  it("asks with Enter, shows the question at once and then the answer", async () => {
    vi.spyOn(tutorService, "getChat").mockResolvedValue({ messages: [], has_transcript: true });
    let answer!: (value: Awaited<ReturnType<typeof tutorService.ask>>) => void;
    const ask = vi.spyOn(tutorService, "ask").mockReturnValue(
      new Promise((resolve) => {
        answer = resolve;
      })
    );
    render(<TutorPanel lessonId={3} onClose={() => {}} />);
    await flush();

    fireEvent.change(input(), { target: { value: "  Why is the sky blue?  " } });
    fireEvent.keyDown(input(), { key: "Enter" });
    expect(ask).toHaveBeenCalledWith(3, "Why is the sky blue?", null);
    expect(ask).toHaveBeenCalledTimes(1);
    expect(screen.getByText("Why is the sky blue?")).toBeInTheDocument();
    expect(screen.getByText("The tutor is thinking…")).toBeInTheDocument();
    expect(input()).toHaveValue("");
    // The mascot thinks while the answer is written.
    expect(useAgentStore.getState().mood).toBe("thinking");

    // A second Enter while waiting doesn't send again.
    fireEvent.change(input(), { target: { value: "Another?" } });
    fireEvent.keyDown(input(), { key: "Enter" });
    expect(ask).toHaveBeenCalledTimes(1);

    await act(async () => {
      answer({
        question: msg("user", "Why is the sky blue?"),
        answer: msg("assistant", "Rayleigh scattering [2:10]."),
      });
    });
    expect(screen.queryByText("The tutor is thinking…")).not.toBeInTheDocument();
    expect(screen.getByText(/Rayleigh scattering/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Play the video from 2:10" })).toBeInTheDocument();
  });

  it("Shift+Enter makes a new line instead of sending", async () => {
    vi.spyOn(tutorService, "getChat").mockResolvedValue({ messages: [], has_transcript: true });
    const ask = vi.spyOn(tutorService, "ask");
    render(<TutorPanel lessonId={3} onClose={() => {}} />);
    await flush();
    fireEvent.change(input(), { target: { value: "Line one" } });
    fireEvent.keyDown(input(), { key: "Enter", shiftKey: true });
    expect(ask).not.toHaveBeenCalled();
  });

  it("attaches the moment the video is at", async () => {
    vi.spyOn(tutorService, "getChat").mockResolvedValue({ messages: [], has_transcript: true });
    const ask = vi.spyOn(tutorService, "ask").mockResolvedValue({
      question: msg("user", "What's this?", { at_seconds: 95 }),
      answer: msg("assistant", "That's the light reaction."),
    });
    render(<TutorPanel lessonId={3} onClose={() => {}} />);
    await flush();
    expect(screen.queryByRole("button", { name: /Ask about/ })).not.toBeInTheDocument();

    act(() => usePlayerStore.setState({ currentTime: 95 }));
    fireEvent.click(screen.getByRole("button", { name: "Ask about 1:35" }));
    // The attached moment stays put while the video plays on.
    act(() => usePlayerStore.setState({ currentTime: 99 }));
    expect(screen.getByText("About 1:35")).toBeInTheDocument();

    fireEvent.change(input(), { target: { value: "What's this?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask" }));
    await flush();
    expect(ask).toHaveBeenCalledWith(3, "What's this?", 95);
    expect(screen.queryByText("About 1:35")).not.toBeInTheDocument();
  });

  it("a moment can be taken off again", async () => {
    vi.spyOn(tutorService, "getChat").mockResolvedValue({ messages: [], has_transcript: true });
    usePlayerStore.setState({ currentTime: 30 });
    render(<TutorPanel lessonId={3} onClose={() => {}} />);
    await flush();
    fireEvent.click(screen.getByRole("button", { name: "Ask about 0:30" }));
    fireEvent.click(screen.getByRole("button", { name: "Don't attach 0:30" }));
    expect(screen.getByRole("button", { name: "Ask about 0:30" })).toBeInTheDocument();
  });

  it("gives the question back with the error when asking fails", async () => {
    vi.spyOn(tutorService, "getChat").mockResolvedValue({ messages: [], has_transcript: true });
    vi.spyOn(tutorService, "ask").mockRejectedValue(
      Object.assign(new Error("busy"), {
        isAxiosError: true,
        response: { data: { detail: "The AI tutor is busy right now." } },
      })
    );
    render(<TutorPanel lessonId={3} onClose={() => {}} />);
    await flush();
    fireEvent.change(input(), { target: { value: "Hello?" } });
    fireEvent.keyDown(input(), { key: "Enter" });
    await flush();
    expect(screen.getByRole("alert")).toHaveTextContent("The AI tutor is busy right now.");
    expect(input()).toHaveValue("Hello?");
    expect(within(screen.getByRole("log")).queryByText("Hello?")).not.toBeInTheDocument();
  });

  it("offers starter questions on an empty chat and says when there are no captions", async () => {
    vi.spyOn(tutorService, "getChat").mockResolvedValue({ messages: [], has_transcript: false });
    const ask = vi.spyOn(tutorService, "ask").mockResolvedValue({
      question: msg("user", "Explain this video simply"),
      answer: msg("assistant", "Sure.", { grounded: false }),
    });
    render(<TutorPanel lessonId={3} onClose={() => {}} />);
    await flush();
    expect(screen.getByText(/has no captions/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Explain this video simply" }));
    await flush();
    expect(ask).toHaveBeenCalledWith(3, "Explain this video simply", null);
    expect(screen.getByText(/Not from the video's captions/)).toBeInTheDocument();
  });

  it("clears the chat only after a second press", async () => {
    vi.spyOn(tutorService, "getChat").mockResolvedValue({
      messages: [msg("user", "Old question"), msg("assistant", "Old answer")],
      has_transcript: true,
    });
    const clear = vi.spyOn(tutorService, "clearChat").mockResolvedValue();
    render(<TutorPanel lessonId={3} onClose={() => {}} />);
    await flush();
    fireEvent.click(screen.getByRole("button", { name: "Clear chat" }));
    fireEvent.click(screen.getByRole("button", { name: "Keep it" }));
    expect(clear).not.toHaveBeenCalled();
    expect(screen.getByText("Old answer")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Clear chat" }));
    fireEvent.click(screen.getByRole("button", { name: "Delete" }));
    await flush();
    expect(clear).toHaveBeenCalledWith(3);
    expect(screen.queryByText("Old answer")).not.toBeInTheDocument();
  });

  it("minimises, and on a phone gets out of the way when a moment is played", async () => {
    vi.spyOn(tutorService, "getChat").mockResolvedValue({
      messages: [msg("assistant", "See [0:45].")],
      has_transcript: true,
    });
    render(<TutorPanel lessonId={3} onClose={() => {}} />);
    await flush();
    const minimise = screen.getByRole("button", { name: "Minimise the chat" });
    expect(minimise).toHaveAttribute("aria-expanded", "true");
    fireEvent.click(minimise);
    expect(screen.queryByRole("log")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Show the chat" }));
    expect(screen.getByRole("log")).toBeInTheDocument();

    // Wide screen: the panel stays open beside the video.
    fireEvent.click(screen.getByRole("button", { name: "Play the video from 0:45" }));
    expect(screen.getByRole("log")).toBeInTheDocument();

    const width = window.innerWidth;
    Object.defineProperty(window, "innerWidth", { configurable: true, value: 390 });
    try {
      fireEvent.click(screen.getByRole("button", { name: "Play the video from 0:45" }));
      expect(playFrom).toHaveBeenLastCalledWith(45);
      expect(screen.queryByRole("log")).not.toBeInTheDocument();
    } finally {
      Object.defineProperty(window, "innerWidth", { configurable: true, value: width });
    }
  });

  it("closes with Escape or the close button", async () => {
    vi.spyOn(tutorService, "getChat").mockResolvedValue({ messages: [], has_transcript: true });
    const onClose = vi.fn();
    render(<TutorPanel lessonId={3} onClose={onClose} />);
    await flush();
    expect(input()).toHaveFocus();
    fireEvent.keyDown(input(), { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole("button", { name: "Close the tutor" }));
    expect(onClose).toHaveBeenCalledTimes(2);
  });

  it("offers a retry when the chat can't be loaded", async () => {
    const getChat = vi
      .spyOn(tutorService, "getChat")
      .mockRejectedValueOnce(new Error("down"))
      .mockResolvedValueOnce({ messages: [msg("assistant", "Back again")], has_transcript: true });
    render(<TutorPanel lessonId={3} onClose={() => {}} />);
    await flush();
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    await flush();
    expect(getChat).toHaveBeenCalledTimes(2);
    expect(screen.getByText("Back again")).toBeInTheDocument();
  });
});
