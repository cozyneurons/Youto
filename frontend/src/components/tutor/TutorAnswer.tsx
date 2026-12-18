import { Fragment } from "react";
import { formatTime, parseTutorText, type Inline } from "../../utils/tutorText";

interface TimeButtonProps {
  seconds: number;
  onPlay: (seconds: number) => void;
  label?: string;
}

/** A video time as a button that plays the video from there. */
export function TimeButton({ seconds, onPlay, label }: TimeButtonProps) {
  const text = label ?? formatTime(seconds);
  return (
    <button
      type="button"
      onClick={() => onPlay(seconds)}
      aria-label={`Play the video from ${text}`}
      className="mx-0.5 inline-flex items-center gap-1 rounded-full border-2 border-neo-ink bg-neo-yellow px-2 py-px align-baseline font-mono text-[0.78rem] font-medium leading-tight text-neo-ink shadow-[2px_2px_0_#171717] transition-transform hover:-translate-y-px focus-visible:outline focus-visible:outline-4 focus-visible:outline-neo-purple active:translate-y-0 motion-reduce:transition-none"
    >
      <span aria-hidden="true">▶</span>
      {text}
    </button>
  );
}

function Inlines({ inlines, onPlay }: { inlines: Inline[]; onPlay: (s: number) => void }) {
  return (
    <>
      {inlines.map((part, i) => {
        switch (part.kind) {
          case "bold":
            return <strong key={i}>{part.text}</strong>;
          case "code":
            return (
              <code key={i} className="rounded bg-neo-ink/10 px-1 py-px font-mono text-[0.85em]">
                {part.text}
              </code>
            );
          case "time":
            return <TimeButton key={i} seconds={part.seconds} label={part.label} onPlay={onPlay} />;
          default:
            return <Fragment key={i}>{part.text}</Fragment>;
        }
      })}
    </>
  );
}

/**
 * An AI tutor answer: paragraphs, lists, code and bold, with every cited time as a button
 * that plays the video from there. Built from React elements only, so nothing in the answer
 * can inject HTML.
 */
export default function TutorAnswer({
  text,
  onPlay,
}: {
  text: string;
  onPlay: (seconds: number) => void;
}) {
  const blocks = parseTutorText(text);
  return (
    <div className="flex flex-col gap-2">
      {blocks.map((block, i) => {
        if (block.kind === "code") {
          return (
            <pre
              key={i}
              className="overflow-x-auto rounded-lg border-2 border-neo-ink bg-neo-ink px-3 py-2 font-mono text-[0.8rem] leading-relaxed text-neo-paper"
            >
              <code>{block.text}</code>
            </pre>
          );
        }
        if (block.kind === "list") {
          const List = block.ordered ? "ol" : "ul";
          return (
            <List
              key={i}
              className={`flex flex-col gap-1 pl-5 ${block.ordered ? "list-decimal" : "list-disc"}`}
            >
              {block.items.map((item, j) => (
                <li key={j}>
                  <Inlines inlines={item} onPlay={onPlay} />
                </li>
              ))}
            </List>
          );
        }
        return (
          <p key={i} className="whitespace-pre-line">
            <Inlines inlines={block.inlines} onPlay={onPlay} />
          </p>
        );
      })}
    </div>
  );
}
