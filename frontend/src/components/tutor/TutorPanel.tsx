import { useEffect, useId, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { tutorService } from "../../services/tutorService";
import { withAgent } from "../../store/agentStore";
import { usePlayerStore } from "../../store/playerStore";
import type { TutorMessage } from "../../types";
import { getErrorMessage } from "../../utils/errors";
import { formatTime } from "../../utils/tutorText";
import { playFrom } from "../../utils/videoControl";
import TutorAnswer, { TimeButton } from "./TutorAnswer";

/** Same limit as the API (schemas/tutor.py MAX_QUESTION_CHARS). */
export const MAX_QUESTION_CHARS = 1000;
/** Show the character count once a question gets this long. */
const COUNT_FROM = 800;
/** Below this width the open panel covers the video, so playing a moment minimises it. */
const NARROW_SCREEN = 640;

const STARTERS = [
  "Explain this video simply",
  "What are the key takeaways?",
  "Give me a real-world example",
];

interface Props {
  lessonId: number;
  onClose: () => void;
}

type LoadState = "loading" | "ready" | "error";

/** The AI mascot's button, where focus goes back when the panel closes. */
function focusMascot() {
  document.querySelector<HTMLButtonElement>("[data-agent-button]")?.focus();
}

/**
 * "Ask about this video": a chat with the AI tutor beside the lesson's video. Questions can be
 * about the moment the video is at; answers cite times as buttons that play the video there.
 * The chat is saved per user and lesson. Opened from the AI mascot.
 */
export default function TutorPanel({ lessonId, onClose }: Props) {
  const [loadState, setLoadState] = useState<LoadState>("loading");
  const [messages, setMessages] = useState<TutorMessage[]>([]);
  const [hasTranscript, setHasTranscript] = useState(true);
  const [draft, setDraft] = useState("");
  /** The moment attached to the next question (seconds), or null. */
  const [moment, setMoment] = useState<number | null>(null);
  const [pending, setPending] = useState<{ question: string; at: number | null } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirmClear, setConfirmClear] = useState(false);
  /** Minimised to its title bar, e.g. to watch the moment an answer points to. */
  const [collapsed, setCollapsed] = useState(false);
  const [reloads, setReloads] = useState(0);
  const currentTime = usePlayerStore((s) => s.currentTime);

  const panelRef = useRef<HTMLElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const logRef = useRef<HTMLDivElement>(null);
  // Set synchronously, so Enter pressed twice can't send the question twice.
  const asking = useRef(false);
  const titleId = useId();
  const bodyId = useId();
  const inputId = useId();
  const hintId = useId();

  useEffect(() => {
    let isActive = true;
    setLoadState("loading");
    tutorService
      .getChat(lessonId)
      .then((chat) => {
        if (!isActive) return;
        setMessages(chat.messages);
        setHasTranscript(chat.has_transcript);
        setLoadState("ready");
      })
      .catch(() => {
        if (isActive) setLoadState("error");
      });
    return () => {
      isActive = false;
    };
  }, [lessonId, reloads]);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  // Keep the newest message in view.
  useEffect(() => {
    const log = logRef.current;
    if (log) log.scrollTop = log.scrollHeight;
  }, [messages, pending, loadState]);

  const close = () => {
    onClose();
    focusMascot();
  };

  /** Play the video from a cited moment; on a phone, get the panel out of the way. */
  const play = (seconds: number) => {
    playFrom(seconds);
    if (window.innerWidth < NARROW_SCREEN) setCollapsed(true);
  };

  const ask = async (text: string) => {
    const question = text.trim();
    if (!question || asking.current) return;
    asking.current = true;
    const at = moment;
    setPending({ question, at });
    setDraft("");
    setMoment(null);
    setError(null);
    setConfirmClear(false);
    try {
      const exchange = await withAgent(
        panelRef.current,
        {
          working: "Thinking about your question…",
          done: "There you go!",
          failed: "I couldn't answer that just now.",
        },
        () => tutorService.ask(lessonId, question, at)
      );
      setMessages((list) => [...list, exchange.question, exchange.answer]);
      setCollapsed(false);
    } catch (err) {
      setError(getErrorMessage(err, "Couldn't answer that right now. Please try again."));
      // Give the question back, so it can be sent again.
      setDraft(question);
      setMoment(at);
    } finally {
      asking.current = false;
      setPending(null);
      inputRef.current?.focus();
    }
  };

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    void ask(draft);
  };

  const onInputKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      void ask(draft);
    }
  };

  const onPanelKeyDown = (e: KeyboardEvent<HTMLElement>) => {
    if (e.key === "Escape") {
      e.stopPropagation();
      close();
    }
  };

  const clearChat = async () => {
    setConfirmClear(false);
    setError(null);
    try {
      await tutorService.clearChat(lessonId);
      setMessages([]);
      inputRef.current?.focus();
    } catch (err) {
      setError(getErrorMessage(err, "Couldn't clear the chat. Please try again."));
    }
  };

  const busy = pending !== null;
  const canAttach = currentTime !== null && moment === null;

  return (
    <section
      ref={panelRef}
      role="dialog"
      aria-modal="false"
      aria-labelledby={titleId}
      onKeyDown={onPanelKeyDown}
      data-testid="tutor-panel"
      className="agent-bubble fixed inset-x-2 bottom-[92px] z-[140] flex max-h-[52dvh] flex-col overflow-hidden rounded-[20px] border-3 border-neo-ink bg-neo-surface text-neo-ink shadow-neo-md sm:inset-x-auto sm:bottom-[108px] sm:right-6 sm:max-h-[min(560px,calc(100dvh-140px))] sm:w-[400px]"
    >
      <header
        className={`flex items-start justify-between gap-3 border-neo-ink bg-neo-purple px-4 py-3 ${
          collapsed ? "" : "border-b-3"
        }`}
      >
        <div>
          <p className="font-mono text-[0.68rem] font-medium uppercase tracking-[0.08em] text-neo-ink/70">
            Youto AI tutor
          </p>
          <h2 id={titleId} className="text-base font-bold leading-snug">
            Ask about this video
          </h2>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {messages.length > 0 && !confirmClear && !collapsed && (
            <button
              type="button"
              className="rounded-md px-1 text-sm font-semibold underline decoration-2 underline-offset-[3px] focus-visible:outline focus-visible:outline-4 focus-visible:outline-neo-ink disabled:opacity-50"
              onClick={() => setConfirmClear(true)}
              disabled={busy}
            >
              Clear chat
            </button>
          )}
          <button
            type="button"
            aria-label={collapsed ? "Show the chat" : "Minimise the chat"}
            aria-expanded={!collapsed}
            aria-controls={bodyId}
            className="flex h-9 w-9 items-center justify-center rounded-full border-3 border-neo-ink bg-neo-surface text-base font-bold leading-none shadow-[2px_2px_0_#171717] focus-visible:outline focus-visible:outline-4 focus-visible:outline-neo-ink"
            onClick={() => setCollapsed((c) => !c)}
          >
            <span aria-hidden="true">{collapsed ? "▴" : "▾"}</span>
          </button>
          <button
            type="button"
            aria-label="Close the tutor"
            className="flex h-9 w-9 items-center justify-center rounded-full border-3 border-neo-ink bg-neo-surface text-lg font-bold leading-none shadow-[2px_2px_0_#171717] focus-visible:outline focus-visible:outline-4 focus-visible:outline-neo-ink"
            onClick={close}
          >
            <span aria-hidden="true">×</span>
          </button>
        </div>
      </header>

      <div
        id={bodyId}
        hidden={collapsed}
        className={collapsed ? undefined : "flex min-h-0 flex-1 flex-col"}
      >
        {confirmClear && (
          <div className="flex flex-wrap items-center gap-3 border-b-3 border-neo-ink bg-neo-yellow px-4 py-2 text-sm font-semibold">
            <span>Delete this chat for good?</span>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={() => void clearChat()}
            >
              Delete
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => setConfirmClear(false)}
            >
              Keep it
            </button>
          </div>
        )}

        <div
          ref={logRef}
          role="log"
          aria-live="polite"
          aria-label="Chat with the AI tutor"
          className="flex min-h-[120px] flex-1 flex-col gap-3 overflow-y-auto px-4 py-4"
        >
          {loadState === "loading" && <p className="text-sm text-neo-ink/60">Loading your chat…</p>}
          {loadState === "error" && (
            <div className="text-sm text-neo-ink/75">
              <p>Couldn't load your chat.</p>
              <button
                type="button"
                className="btn btn-ghost btn-sm mt-2"
                onClick={() => setReloads((n) => n + 1)}
              >
                Try again
              </button>
            </div>
          )}
          {loadState === "ready" && messages.length === 0 && !pending && (
            <div className="text-sm leading-relaxed text-neo-ink/80">
              <p>
                Stuck on something? Ask me anything about this video. I answer from what's said in
                it, plus what I know, and point you to the right moment.
              </p>
              {!hasTranscript && (
                <p className="mt-2 text-neo-ink/65">
                  This video has no captions, so my answers come from its title, its description and
                  what I know.
                </p>
              )}
              <ul className="mt-3 flex flex-wrap gap-2" aria-label="Suggested questions">
                {STARTERS.map((starter) => (
                  <li key={starter}>
                    <button
                      type="button"
                      className="rounded-full border-2 border-neo-ink bg-neo-surface px-3 py-1 text-left text-[0.82rem] font-semibold shadow-[2px_2px_0_#171717] hover:bg-neo-blue/40 focus-visible:outline focus-visible:outline-4 focus-visible:outline-neo-purple"
                      onClick={() => void ask(starter)}
                    >
                      {starter}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {messages.map((m) =>
            m.role === "user" ? (
              <UserBubble key={m.id} text={m.content} at={m.at_seconds} onPlay={play} />
            ) : (
              <div
                key={m.id}
                className="max-w-[92%] self-start rounded-2xl rounded-bl-md border-2 border-neo-ink bg-neo-paper px-3 py-2 text-[0.92rem] leading-relaxed"
              >
                <span className="sr-only">Tutor: </span>
                <TutorAnswer text={m.content} onPlay={play} />
                {m.grounded === false && (
                  <p className="mt-1.5 text-xs italic text-neo-ink/60">
                    Not from the video's captions: it has none I could read.
                  </p>
                )}
              </div>
            )
          )}

          {pending && (
            <>
              <UserBubble text={pending.question} at={pending.at} onPlay={play} />
              <div className="self-start rounded-2xl rounded-bl-md border-2 border-neo-ink bg-neo-paper px-3 py-2 text-sm text-neo-ink/70">
                <span className="sr-only">The tutor is thinking…</span>
                <span className="tutor-typing" aria-hidden="true">
                  <span />
                  <span />
                  <span />
                </span>
              </div>
            </>
          )}
        </div>

        <form
          onSubmit={onSubmit}
          className="border-t-3 border-neo-ink bg-neo-surface px-3 pb-3 pt-2.5"
        >
          {error && (
            <p role="alert" className="mb-2 text-sm font-semibold text-red-700">
              {error}
            </p>
          )}
          <div className="mb-2 flex min-h-[28px] flex-wrap items-center gap-2">
            {moment !== null ? (
              <span className="inline-flex items-center gap-1.5 rounded-full border-2 border-neo-ink bg-neo-yellow px-2.5 py-0.5 text-[0.8rem] font-semibold">
                About {formatTime(moment)}
                <button
                  type="button"
                  aria-label={`Don't attach ${formatTime(moment)}`}
                  className="rounded-full px-1 font-bold leading-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-neo-ink"
                  onClick={() => setMoment(null)}
                >
                  ×
                </button>
              </span>
            ) : canAttach ? (
              <button
                type="button"
                className="rounded-full border-2 border-dashed border-neo-ink px-2.5 py-0.5 text-[0.8rem] font-semibold hover:bg-neo-yellow/50 focus-visible:outline focus-visible:outline-4 focus-visible:outline-neo-purple"
                onClick={() => setMoment(currentTime)}
              >
                Ask about {formatTime(currentTime ?? 0)}
              </button>
            ) : (
              <span id={hintId} className="text-xs text-neo-ink/55">
                Tip: type a time like 4:32 to ask about that moment.
              </span>
            )}
          </div>
          <label htmlFor={inputId} className="sr-only">
            Your question
          </label>
          <div className="flex items-end gap-2">
            <textarea
              ref={inputRef}
              id={inputId}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={onInputKeyDown}
              maxLength={MAX_QUESTION_CHARS}
              rows={2}
              placeholder="Ask a question about this video…"
              aria-describedby={canAttach || moment !== null ? undefined : hintId}
              className="max-h-32 min-h-[44px] flex-1 resize-none rounded-xl border-3 border-neo-ink bg-white px-3 py-2 text-base leading-snug placeholder:text-neo-ink/45 focus:outline-none focus-visible:ring-4 focus-visible:ring-neo-purple"
            />
            <button
              type="submit"
              className="btn btn-primary"
              disabled={busy || !draft.trim() || loadState === "loading"}
            >
              {busy ? <span className="spinner-sm" aria-label="Sending" /> : "Ask"}
            </button>
          </div>
          {draft.length >= COUNT_FROM && (
            <p className="mt-1 text-right font-mono text-[0.7rem] text-neo-ink/60">
              {draft.length}/{MAX_QUESTION_CHARS}
            </p>
          )}
        </form>
      </div>
    </section>
  );
}

function UserBubble({
  text,
  at,
  onPlay,
}: {
  text: string;
  at: number | null;
  onPlay: (seconds: number) => void;
}) {
  return (
    <div className="max-w-[88%] self-end rounded-2xl rounded-br-md border-2 border-neo-ink bg-neo-blue px-3 py-2 text-[0.92rem] leading-relaxed">
      <span className="sr-only">You: </span>
      {at !== null && (
        <p className="mb-1">
          <TimeButton seconds={at} onPlay={onPlay} />
        </p>
      )}
      <p className="whitespace-pre-wrap break-words">{text}</p>
    </div>
  );
}
