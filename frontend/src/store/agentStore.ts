import { create } from "zustand";

/**
 * idle: resting, eyes follow the cursor · wave: idle plus a wave · thinking: an AI call is
 * running · happy: it worked · sad: it failed.
 */
export type AgentMood = "idle" | "wave" | "thinking" | "happy" | "sad";

/** home: in its corner (or wherever it was dragged) · guide: leading the tour · task: at an AI feature. */
export type AgentMode = "home" | "guide" | "task";

/** Something the mascot offers in its speech bubble on the current page. */
export interface AgentAction {
  id: string;
  label: string;
  run: () => void;
}

/** How long the mascot cheers (or sulks) at the spot before flying home. */
export const AGENT_LINGER_MS = 1800;

interface AgentState {
  mode: AgentMode;
  /** The element the mascot sits next to; `null` at home. */
  target: HTMLElement | null;
  mood: AgentMood;
  /** A short line shown in a speech bubble and read out to screen readers. */
  message: string | null;
  /** Bumps with every task, so a slow old task can't send a newer one home. */
  taskId: number;
  actions: AgentAction[];

  /** Fly to `el` and look at it (the tour). */
  guide: (el: HTMLElement, mood?: AgentMood) => void;
  /** Leave the tour: cheer first if it was finished, then go home. Does nothing outside the tour. */
  endGuide: (cheer: boolean) => void;
  startTask: (el: HTMLElement | null, message: string) => number;
  finishTask: (id: number, ok: boolean, message: string) => void;
  goHome: () => void;
  addActions: (actions: AgentAction[]) => void;
  removeActions: (ids: string[]) => void;
}

let lingerTimer: ReturnType<typeof setTimeout> | null = null;
function clearLinger() {
  if (lingerTimer) clearTimeout(lingerTimer);
  lingerTimer = null;
}

export const useAgentStore = create<AgentState>((set, get) => ({
  mode: "home",
  target: null,
  mood: "idle",
  message: null,
  taskId: 0,
  actions: [],

  guide: (el, mood = "idle") => {
    clearLinger();
    set({ mode: "guide", target: el, mood, message: null });
  },
  endGuide: (cheer) => {
    if (get().mode !== "guide") return;
    clearLinger();
    if (!cheer) {
      get().goHome();
      return;
    }
    const id = get().taskId + 1;
    set({ mode: "task", taskId: id, mood: "happy", message: "Have fun learning!" });
    lingerTimer = setTimeout(() => {
      if (get().taskId === id) get().goHome();
    }, AGENT_LINGER_MS);
  },
  startTask: (el, message) => {
    clearLinger();
    const id = get().taskId + 1;
    set({ mode: "task", target: el, mood: "thinking", message, taskId: id });
    return id;
  },
  finishTask: (id, ok, message) => {
    if (get().taskId !== id) return;
    clearLinger();
    set({ mood: ok ? "happy" : "sad", message });
    lingerTimer = setTimeout(() => {
      if (get().taskId === id) get().goHome();
    }, AGENT_LINGER_MS);
  },
  goHome: () => {
    clearLinger();
    set({ mode: "home", target: null, mood: "idle", message: null });
  },
  addActions: (actions) =>
    set((s) => {
      const ids = new Set(actions.map((a) => a.id));
      return { actions: [...s.actions.filter((a) => !ids.has(a.id)), ...actions] };
    }),
  removeActions: (ids) => set((s) => ({ actions: s.actions.filter((a) => !ids.includes(a.id)) })),
}));

function isOffScreen(el: HTMLElement): boolean {
  const r = el.getBoundingClientRect();
  return r.bottom < 0 || r.top > window.innerHeight || r.right < 0 || r.left > window.innerWidth;
}

export interface AgentLines {
  /** Shown while the AI works, e.g. "Reading the transcript…". */
  working: string;
  /** Shown when it worked. */
  done: string;
  /** Shown when it failed. */
  failed?: string;
}

/**
 * Runs an AI call with the mascot: it flies to `el`, thinks while `work` runs, then cheers or
 * looks sorry and flies home. The result (or error) of `work` is passed straight through.
 */
export async function withAgent<T>(
  el: HTMLElement | null,
  lines: AgentLines,
  work: () => Promise<T>
): Promise<T> {
  if (el && isOffScreen(el)) {
    const reduce =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    el.scrollIntoView?.({ block: "center", behavior: reduce ? "auto" : "smooth" });
  }
  const id = useAgentStore.getState().startTask(el, lines.working);
  try {
    const result = await work();
    useAgentStore.getState().finishTask(id, true, lines.done);
    return result;
  } catch (err) {
    useAgentStore.getState().finishTask(id, false, lines.failed ?? "Hmm, that didn't work.");
    throw err;
  }
}
