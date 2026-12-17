import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import QuizPanel from "../components/video/QuizPanel";
import { quizService } from "../services/quizService";
import type { Quiz } from "../types";
import { useAgentStore } from "../store/agentStore";

const flush = () => act(async () => {});

function makeQuiz(count = 10): Quiz {
  return {
    questions: Array.from({ length: count }, (_, i) => ({
      question: `Question ${i + 1}?`,
      options: [`Right ${i + 1}`, `Wrong A${i + 1}`, `Wrong B${i + 1}`, `Wrong C${i + 1}`],
      answer_index: 0,
      explanation: `Explanation ${i + 1}`,
    })),
  };
}

describe("QuizPanel", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("says the video has no captions instead of offering to generate", async () => {
    vi.spyOn(quizService, "getQuiz").mockResolvedValue({ quiz: null, has_transcript: false });
    render(<QuizPanel lessonId={1} />);
    await flush();
    expect(screen.getByText(/has no captions/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Generate quiz" })).not.toBeInTheDocument();
  });

  it("generates a quiz and runs it one question at a time to a score", async () => {
    vi.spyOn(quizService, "getQuiz").mockResolvedValue({ quiz: null, has_transcript: true });
    const generate = vi
      .spyOn(quizService, "generateQuiz")
      .mockResolvedValue({ quiz: makeQuiz(), has_transcript: true });

    render(<QuizPanel lessonId={7} />);
    await flush();
    fireEvent.click(screen.getByRole("button", { name: "Generate quiz" }));
    await flush();
    expect(generate).toHaveBeenCalledWith(7, false);

    // Q1 right.
    expect(screen.getByText("Question 1 of 10")).toBeInTheDocument();
    expect(screen.queryByText("Question 2?")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Right 1/ }));
    expect(screen.getByRole("status")).toHaveTextContent("Correct!");
    expect(screen.getByRole("status")).toHaveTextContent("Explanation 1");
    // Answers lock after the first pick.
    expect(screen.getByRole("button", { name: /Wrong A1/ })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Next question" }));

    // Q2 wrong.
    fireEvent.click(screen.getByRole("button", { name: /Wrong A2/ }));
    expect(screen.getByRole("status")).toHaveTextContent("Not quite. The answer is A.");
    fireEvent.click(screen.getByRole("button", { name: "Next question" }));

    // Q3–Q10 right.
    for (let i = 3; i <= 10; i++) {
      fireEvent.click(screen.getByRole("button", { name: new RegExp(`Right ${i}\\b`) }));
      fireEvent.click(
        screen.getByRole("button", { name: i === 10 ? "See score" : "Next question" })
      );
    }
    expect(screen.getByText("9/10")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(screen.getByText("Question 1 of 10")).toBeInTheDocument();
  });

  it("offers the quiz in the mascot's bubble and sends the mascot to it while it writes", async () => {
    useAgentStore.setState({ actions: [] });
    vi.spyOn(quizService, "getQuiz").mockResolvedValue({ quiz: null, has_transcript: true });
    let finish: (v: { quiz: Quiz; has_transcript: boolean }) => void = () => {};
    const generate = vi.spyOn(quizService, "generateQuiz").mockReturnValue(
      new Promise((resolve) => {
        finish = resolve;
      })
    );
    render(<QuizPanel lessonId={8} />);
    await flush();

    const action = useAgentStore.getState().actions.find((a) => a.id === "lesson-quiz");
    expect(action?.label).toBe("Write me a quiz");
    act(() => action!.run());
    // A second press while it's writing doesn't start another request.
    fireEvent.click(screen.getByRole("button", { name: /Writing 10 questions/ }));
    expect(generate).toHaveBeenCalledTimes(1);
    expect(useAgentStore.getState()).toMatchObject({ mood: "thinking" });
    expect(useAgentStore.getState().target?.tagName).toBe("SECTION");

    await act(async () => finish({ quiz: makeQuiz(), has_transcript: true }));
    expect(screen.getByText("Question 1 of 10")).toBeInTheDocument();
    expect(useAgentStore.getState().actions.find((a) => a.id === "lesson-quiz")?.label).toBe(
      "Quiz me on this video"
    );
  });

  it("offers a saved quiz and regenerates it on New quiz", async () => {
    vi.spyOn(quizService, "getQuiz").mockResolvedValue({ quiz: makeQuiz(), has_transcript: true });
    const generate = vi
      .spyOn(quizService, "generateQuiz")
      .mockResolvedValue({ quiz: makeQuiz(), has_transcript: true });

    render(<QuizPanel lessonId={3} />);
    await flush();
    expect(screen.getByText("10 questions are ready for this video.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "New quiz" }));
    await flush();
    expect(generate).toHaveBeenCalledWith(3, true);
    expect(screen.getByText("Question 1 of 10")).toBeInTheDocument();
  });

  it("shows the server's message when generation fails", async () => {
    vi.spyOn(quizService, "getQuiz").mockResolvedValue({ quiz: null, has_transcript: true });
    vi.spyOn(quizService, "generateQuiz").mockRejectedValue(
      Object.assign(new Error("503"), {
        isAxiosError: true,
        response: { status: 503, data: { detail: "The AI quiz service is busy right now." } },
      })
    );

    render(<QuizPanel lessonId={1} />);
    await flush();
    fireEvent.click(screen.getByRole("button", { name: "Generate quiz" }));
    await flush();
    expect(screen.getByRole("alert")).toHaveTextContent("The AI quiz service is busy right now.");
    expect(screen.getByRole("button", { name: "Generate quiz" })).toBeEnabled();
  });
});
