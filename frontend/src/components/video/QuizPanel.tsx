import { useEffect, useRef, useState, type ReactNode } from "react";
import { quizService } from "../../services/quizService";
import type { Quiz } from "../../types";
import { getErrorMessage } from "../../utils/errors";
import { withAgent } from "../../store/agentStore";
import { useAgentActions } from "../../hooks/useAgentActions";

interface Props {
  lessonId: number;
}

type LoadState = "loading" | "ready" | "error";

const OPTION_LETTERS = ["A", "B", "C", "D"];

/** Card that generates a 10-question AI quiz for a lesson and runs it one question at a time. */
export default function QuizPanel({ lessonId }: Props) {
  const [loadState, setLoadState] = useState<LoadState>("loading");
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [hasTranscript, setHasTranscript] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [generateError, setGenerateError] = useState<string | null>(null);
  // Quiz run: null = not started yet.
  const [current, setCurrent] = useState<number | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [score, setScore] = useState(0);
  const sectionRef = useRef<HTMLElement>(null);
  // Set synchronously, so a double press (or a press plus the mascot) can't start two requests.
  const generating = useRef(false);

  useEffect(() => {
    let isActive = true;
    quizService
      .getQuiz(lessonId)
      .then((data) => {
        if (!isActive) return;
        setQuiz(data.quiz);
        setHasTranscript(data.has_transcript);
        setLoadState("ready");
      })
      .catch(() => {
        if (isActive) setLoadState("error");
      });
    return () => {
      isActive = false;
    };
  }, [lessonId]);

  const startRun = () => {
    setCurrent(0);
    setSelected(null);
    setScore(0);
  };

  /** `spot` is where the AI mascot flies while it works: the button pressed, or the card. */
  const generate = async (regenerate: boolean, spot: HTMLElement | null) => {
    if (generating.current) return;
    generating.current = true;
    setIsGenerating(true);
    setGenerateError(null);
    try {
      const data = await withAgent(
        spot,
        {
          working: "Writing 10 questions…",
          done: "Quiz ready. Good luck!",
          failed: "I couldn't write a quiz just now.",
        },
        () => quizService.generateQuiz(lessonId, regenerate)
      );
      setQuiz(data.quiz);
      startRun();
    } catch (err) {
      setGenerateError(getErrorMessage(err, "Couldn't generate a quiz right now."));
    } finally {
      generating.current = false;
      setIsGenerating(false);
    }
  };

  const choose = (index: number) => {
    if (!quiz || current === null || selected !== null) return;
    setSelected(index);
    if (index === quiz.questions[current].answer_index) setScore((s) => s + 1);
  };

  const next = () => {
    if (current === null) return;
    setCurrent(current + 1);
    setSelected(null);
  };

  // The AI mascot's speech bubble offers the quiz when this video can have one.
  const canQuiz = loadState === "ready" && (quiz !== null || hasTranscript);
  useAgentActions(
    canQuiz
      ? [
          {
            id: "lesson-quiz",
            label: quiz ? "Quiz me on this video" : "Write me a quiz",
            run: () => {
              if (quiz) {
                startRun();
                sectionRef.current?.scrollIntoView?.({ block: "center", behavior: "smooth" });
              } else {
                void generate(false, sectionRef.current);
              }
            },
          },
        ]
      : []
  );

  const errorText = generateError && (
    <p role="alert" className="mt-3 text-sm font-semibold text-red-700">
      {generateError}
    </p>
  );

  const generateButton = (label: string, regenerate: boolean, variant = "btn-primary") => (
    <button
      type="button"
      className={`btn ${variant}`}
      onClick={(e) => void generate(regenerate, e.currentTarget)}
      disabled={isGenerating}
    >
      {isGenerating ? (
        <>
          <span className="spinner-sm" /> Writing 10 questions…
        </>
      ) : (
        label
      )}
    </button>
  );

  let body: ReactNode;
  if (loadState === "loading") {
    body = <p className="text-sm text-neo-ink/60">Loading quiz…</p>;
  } else if (loadState === "error") {
    body = (
      <p role="alert" className="text-sm text-neo-ink/70">
        Couldn't load the quiz for this video.
      </p>
    );
  } else if (!quiz) {
    body = hasTranscript ? (
      <div>
        <p className="mb-4 text-sm text-neo-ink/70">
          Test yourself with 10 multiple-choice questions written by AI from this video's
          transcript.
        </p>
        {generateButton("Generate quiz", false)}
        {errorText}
      </div>
    ) : (
      <p className="text-sm text-neo-ink/70">
        This video has no captions, so a quiz can't be made from it.
      </p>
    );
  } else if (current === null) {
    body = (
      <div>
        <p className="mb-4 text-sm text-neo-ink/70">
          {quiz.questions.length} questions are ready for this video.
        </p>
        <div className="flex flex-wrap gap-3">
          <button type="button" className="btn btn-primary" onClick={startRun}>
            Start quiz
          </button>
          {generateButton("New quiz", true, "btn-ghost")}
        </div>
        {errorText}
      </div>
    );
  } else if (current >= quiz.questions.length) {
    const total = quiz.questions.length;
    body = (
      <div>
        <p className="font-mono text-xs uppercase tracking-[0.08em] text-neo-ink/60">Your score</p>
        <p className="mb-2 text-4xl font-bold tracking-[-0.03em]" aria-live="polite">
          {score}/{total}
        </p>
        <p className="mb-4 text-sm text-neo-ink/70">
          {score === total
            ? "Perfect score!"
            : score >= total * 0.7
              ? "Nice work."
              : "Rewatch the video and try again."}
        </p>
        <div className="flex flex-wrap gap-3">
          <button type="button" className="btn btn-primary" onClick={startRun}>
            Try again
          </button>
          {generateButton("New quiz", true, "btn-ghost")}
        </div>
        {errorText}
      </div>
    );
  } else {
    const q = quiz.questions[current];
    const answered = selected !== null;
    const isLast = current === quiz.questions.length - 1;
    body = (
      <div>
        <div className="mb-3 flex items-center justify-between gap-3">
          <span className="font-mono text-xs uppercase tracking-[0.08em] text-neo-ink/60">
            Question {current + 1} of {quiz.questions.length}
          </span>
          <span className="font-mono text-xs text-neo-ink/60">Score {score}</span>
        </div>
        <div className="mb-4 flex gap-1" aria-hidden="true">
          {quiz.questions.map((_, index) => (
            <span
              key={index}
              className={`h-2 flex-1 rounded-full border-2 border-neo-ink ${
                index < current ? "bg-neo-blue" : "bg-neo-surface"
              }`}
            />
          ))}
        </div>
        <p className="mb-4 text-lg font-semibold leading-snug">{q.question}</p>
        <div className="flex flex-col gap-2" role="group" aria-label="Answer options">
          {q.options.map((option, index) => {
            const isCorrect = index === q.answer_index;
            const isChosen = index === selected;
            let tone = "bg-neo-surface hover:bg-neo-yellow/40";
            if (answered && isCorrect) tone = "bg-neo-green";
            else if (answered && isChosen) tone = "bg-neo-pink";
            else if (answered) tone = "bg-neo-surface opacity-60";
            return (
              <button
                key={index}
                type="button"
                onClick={() => choose(index)}
                disabled={answered}
                aria-pressed={isChosen}
                className={`flex items-start gap-3 rounded-xl border-3 border-neo-ink px-4 py-3 text-left font-medium shadow-neo transition-colors disabled:cursor-default ${tone}`}
              >
                <span className="font-mono text-sm">{OPTION_LETTERS[index]}</span>
                <span className="flex-1">{option}</span>
                {answered && isCorrect && <span aria-label="correct answer">✓</span>}
                {answered && isChosen && !isCorrect && <span aria-label="your answer">✗</span>}
              </button>
            );
          })}
        </div>
        {answered && (
          <div className="mt-4" role="status">
            <p className="font-bold">
              {selected === q.answer_index
                ? "Correct!"
                : `Not quite. The answer is ${OPTION_LETTERS[q.answer_index]}.`}
            </p>
            {q.explanation && <p className="mt-1 text-sm text-neo-ink/80">{q.explanation}</p>}
            <button type="button" className="btn btn-primary mt-4" onClick={next}>
              {isLast ? "See score" : "Next question"}
            </button>
          </div>
        )}
      </div>
    );
  }

  return (
    <section
      ref={sectionRef}
      aria-labelledby="quiz-title"
      className="mt-6 rounded-[22px] border-3 border-neo-ink bg-neo-surface p-5 shadow-neo sm:p-6"
    >
      <h3 id="quiz-title" className="mb-3 text-xl font-bold tracking-[-0.02em]">
        Quiz
      </h3>
      {body}
    </section>
  );
}
