import { useState, useEffect, useCallback, useRef } from "react";
import React from "react";
import { notesService } from "../../services/notesService";
import { NOTES_AUTOSAVE_DELAY_MS } from "../../utils/constants";
import { courseService } from "../../services/courseService";
import RichTextEditor from "./RichTextEditor";
import { renderRichTextWithTimestamps } from "../../utils/timestampParser";
import { getErrorMessage } from "../../utils/errors";
import { withAgent } from "../../store/agentStore";

interface Props {
  lessonId: number;
  summary?: string | null;
  /**
   * Set when the AI mascot was asked to summarise this video: the panel opens its Summary tab
   * and generates one if there isn't one yet, then calls `onSummaryRequestDone`.
   */
  summaryRequested?: boolean;
  onSummaryRequestDone?: () => void;
}

// Saves flushed on unmount, per lesson. A remount waits for them before loading, so it never
// starts editing from a copy older than the last edit.
const flushedSaves = new Map<number, Promise<void>>();

type LoadState = "loading" | "ready" | "error";
type SaveStatus = "saved" | "pending" | "saving" | "error";

export default function NotesPanel({
  lessonId,
  summary: initialSummary,
  summaryRequested = false,
  onSummaryRequestDone,
}: Props) {
  const [notes, setNotes] = useState("");
  const [loadState, setLoadState] = useState<LoadState>("loading");
  const [loadAttempt, setLoadAttempt] = useState(0);
  const [saveStatus, setSaveStatus] = useState<SaveStatus>("saved");
  const [tab, setTab] = useState<"edit" | "view" | "summary">("edit");
  const [summary, setSummary] = useState<string | null | undefined>(initialSummary);
  const [isGenerating, setIsGenerating] = useState(false);
  const [generateError, setGenerateError] = useState<string | null>(null);
  const currentLessonId = React.useRef(lessonId);
  // The edit waiting for the autosave timer; flushed on unmount so it is never dropped.
  const pendingSave = useRef<{ lessonId: number; value: string } | null>(null);
  const saveTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const saveSeq = useRef(0);
  const latestNotes = useRef("");
  const panelRef = useRef<HTMLDivElement>(null);
  const summaryButtonRef = useRef<HTMLButtonElement>(null);
  // Set synchronously, so a double press (or a press plus the mascot) can't start two requests.
  const generating = useRef(false);

  useEffect(() => {
    currentLessonId.current = lessonId;
    setSummary(initialSummary);
    setIsGenerating(false);
    setGenerateError(null);
  }, [lessonId, initialSummary]);

  // Load the saved notes. Until this succeeds the editor is not shown, so an empty editor can
  // never autosave over notes that merely failed to load (FE-8).
  useEffect(() => {
    let isActive = true;
    setLoadState("loading");
    setNotes("");
    (flushedSaves.get(lessonId) ?? Promise.resolve())
      .then(() => notesService.getNotes(lessonId))
      .then((n) => {
        if (!isActive) return;
        latestNotes.current = n ?? "";
        setNotes(n ?? "");
        setSaveStatus("saved");
        setLoadState("ready");
      })
      .catch(() => {
        if (isActive) setLoadState("error");
      });
    return () => {
      isActive = false;
    };
  }, [lessonId, loadAttempt]);

  const save = useCallback(async (targetLessonId: number, value: string) => {
    const seq = ++saveSeq.current;
    setSaveStatus("saving");
    try {
      await notesService.saveNotes(targetLessonId, value);
      if (seq === saveSeq.current && !pendingSave.current) setSaveStatus("saved");
    } catch {
      if (seq === saveSeq.current && currentLessonId.current === targetLessonId) {
        setSaveStatus("error");
      }
    }
  }, []);

  // Flush a pending autosave when the lesson changes or the panel unmounts (e.g. the user
  // switches to the Playlist tab), instead of dropping the last edit.
  useEffect(() => {
    return () => {
      if (saveTimer.current) clearTimeout(saveTimer.current);
      saveTimer.current = null;
      const pending = pendingSave.current;
      pendingSave.current = null;
      if (!pending) return;
      const flushed = notesService
        .saveNotes(pending.lessonId, pending.value)
        .catch(() => {})
        .finally(() => {
          if (flushedSaves.get(pending.lessonId) === flushed) flushedSaves.delete(pending.lessonId);
        });
      flushedSaves.set(pending.lessonId, flushed);
    };
  }, [lessonId]);

  const handleChange = (value: string) => {
    if (loadState !== "ready") return;
    setNotes(value);
    latestNotes.current = value;
    setSaveStatus("pending");
    pendingSave.current = { lessonId, value };
    if (saveTimer.current) clearTimeout(saveTimer.current);
    saveTimer.current = setTimeout(() => {
      saveTimer.current = null;
      const pending = pendingSave.current;
      pendingSave.current = null;
      if (pending) void save(pending.lessonId, pending.value);
    }, NOTES_AUTOSAVE_DELAY_MS);
  };

  const retrySave = () => {
    if (saveTimer.current) clearTimeout(saveTimer.current);
    saveTimer.current = null;
    pendingSave.current = null;
    void save(lessonId, latestNotes.current);
  };

  /** `spot` is where the AI mascot flies while it works: the button pressed, or the panel. */
  const handleGenerateSummary = async (spot: HTMLElement | null) => {
    if (generating.current) return;
    generating.current = true;
    setIsGenerating(true);
    setGenerateError(null);
    const targetLessonId = lessonId;
    try {
      const data = await withAgent(
        spot,
        {
          working: "Reading the video…",
          done: "Your summary is ready!",
          failed: "I couldn't summarise this one.",
        },
        () => courseService.generateSummary(targetLessonId)
      );
      if (currentLessonId.current === targetLessonId) {
        setSummary(data.summary);
      }
    } catch (err: any) {
      if (currentLessonId.current === targetLessonId) {
        setGenerateError(getErrorMessage(err, "Failed to generate summary."));
      }
    } finally {
      generating.current = false;
      if (currentLessonId.current === targetLessonId) {
        setIsGenerating(false);
      }
    }
  };

  // Asked from the mascot's speech bubble: show the summary, writing it first if needed.
  const generateRef = useRef(handleGenerateSummary);
  useEffect(() => {
    generateRef.current = handleGenerateSummary;
  });
  const [autoGenerate, setAutoGenerate] = useState(false);
  useEffect(() => {
    if (!summaryRequested) return;
    onSummaryRequestDone?.();
    setTab("summary");
    if (summary) panelRef.current?.scrollIntoView?.({ block: "nearest", behavior: "smooth" });
    else setAutoGenerate(true);
  }, [summaryRequested, summary, onSummaryRequestDone]);
  // Once the Summary tab is showing, generate with the mascot perched on its button.
  useEffect(() => {
    if (!autoGenerate || tab !== "summary") return;
    setAutoGenerate(false);
    void generateRef.current(summaryButtonRef.current ?? panelRef.current);
  }, [autoGenerate, tab]);

  return (
    <div className="notes-panel" ref={panelRef}>
      <div className="notes-tabs">
        <button
          className={`tab-btn ${tab === "edit" ? "active" : ""}`}
          onClick={() => setTab("edit")}
        >
          Edit Notes
        </button>
        <button
          className={`tab-btn ${tab === "view" ? "active" : ""}`}
          onClick={() => setTab("view")}
        >
          View Notes
        </button>
        <button
          className={`tab-btn ${tab === "summary" ? "active" : ""}`}
          onClick={() => setTab("summary")}
        >
          Summary
        </button>
        {loadState === "ready" &&
          (saveStatus === "error" ? (
            <button
              type="button"
              className="save-status text-red-600 underline"
              onClick={retrySave}
            >
              Save failed – retry
            </button>
          ) : (
            <span className="save-status">{saveStatus === "saved" ? "✓ Saved" : "Saving…"}</span>
          ))}
      </div>

      {tab !== "summary" && loadState === "loading" ? (
        <div className="notes-view">
          <span className="text-gray-500">Loading notes…</span>
        </div>
      ) : tab !== "summary" && loadState === "error" ? (
        <div className="notes-view flex flex-col items-start gap-3" role="alert">
          <span>Couldn't load your notes. Editing is paused so nothing is overwritten.</span>
          <button
            type="button"
            className="btn btn-sm btn-outline"
            onClick={() => setLoadAttempt((n) => n + 1)}
          >
            Retry
          </button>
        </div>
      ) : tab === "edit" ? (
        <div className="notes-textarea" style={{ padding: 0, overflow: "hidden" }}>
          <RichTextEditor value={notes} onChange={handleChange} />
        </div>
      ) : tab === "view" ? (
        <div className="notes-view summary-text" style={{ whiteSpace: "pre-wrap" }}>
          {notes ? (
            renderRichTextWithTimestamps(notes)
          ) : (
            <span style={{ color: "var(--text-muted)" }}>
              No notes yet. Switch to Edit to write some!
            </span>
          )}
        </div>
      ) : (
        <div className="summary-text" style={{ whiteSpace: "pre-wrap" }}>
          {summary ? (
            renderRichTextWithTimestamps(summary)
          ) : (
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                padding: "2rem",
                textAlign: "center",
              }}
            >
              <p style={{ color: "var(--text-muted)", marginBottom: "1rem" }}>
                No AI summary has been generated for this video yet.
              </p>
              {generateError && (
                <p
                  style={{ color: "var(--color-danger)", marginBottom: "1rem", fontSize: "0.9rem" }}
                >
                  {generateError}
                </p>
              )}
              <button
                ref={summaryButtonRef}
                className="btn btn-primary"
                onClick={(e) => void handleGenerateSummary(e.currentTarget)}
                disabled={isGenerating}
              >
                {isGenerating ? (
                  <>
                    <span className="spinner-sm" /> Generating…
                  </>
                ) : (
                  "Generate AI Summary"
                )}
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
