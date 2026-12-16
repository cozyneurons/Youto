import { useStartDemo } from "../../hooks/useDemo";

/** "Just looking around?" card under the login and sign-up forms. */
export default function DemoCallout() {
  const { start, isStarting, error } = useStartDemo();

  return (
    <aside
      aria-labelledby="demo-callout-title"
      className="mt-8 rounded-[22px] border-3 border-neo-ink bg-neo-yellow p-5 shadow-neo"
    >
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2
            id="demo-callout-title"
            className="font-mono text-xs font-medium uppercase tracking-[0.08em]"
          >
            Just looking around?
          </h2>
          <p className="mt-1 text-sm font-semibold leading-snug">
            Try every feature with a demo account. No sign-up needed.
          </p>
        </div>
        <button
          type="button"
          className="btn btn-sm shrink-0 self-start sm:self-auto"
          onClick={start}
          disabled={isStarting}
        >
          {isStarting ? "Starting demo…" : "Try the demo →"}
        </button>
      </div>
      {error && (
        <p role="alert" className="error-banner">
          {error}
        </p>
      )}
    </aside>
  );
}
