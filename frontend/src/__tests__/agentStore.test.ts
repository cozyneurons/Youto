import { act } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AGENT_LINGER_MS, useAgentStore, withAgent } from "../store/agentStore";

function deferred<T>() {
  let resolve!: (v: T) => void;
  let reject!: (e: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

const lines = { working: "Thinking…", done: "Done!", failed: "Oops." };

beforeEach(() => {
  vi.useFakeTimers();
  useAgentStore.getState().goHome();
});

afterEach(() => {
  vi.useRealTimers();
});

describe("agent store", () => {
  it("flies to the feature, thinks, cheers, then goes home", async () => {
    const button = document.createElement("button");
    const work = deferred<string>();

    const run = withAgent(button, lines, () => work.promise);
    let s = useAgentStore.getState();
    expect(s).toMatchObject({
      mode: "task",
      target: button,
      mood: "thinking",
      message: "Thinking…",
    });

    await act(async () => work.resolve("summary"));
    await expect(run).resolves.toBe("summary");
    s = useAgentStore.getState();
    expect(s.target).toBe(button);
    expect(s).toMatchObject({ mode: "task", mood: "happy", message: "Done!" });

    act(() => vi.advanceTimersByTime(AGENT_LINGER_MS));
    expect(useAgentStore.getState()).toMatchObject({ mode: "home", target: null, mood: "idle" });
  });

  it("looks sorry when the AI call fails, and passes the error on", async () => {
    const work = deferred<string>();
    const run = withAgent(document.createElement("div"), lines, () => work.promise);
    const err = new Error("429");
    const outcome = expect(run).rejects.toBe(err);
    await act(async () => work.reject(err));
    await outcome;
    expect(useAgentStore.getState()).toMatchObject({ mood: "sad", message: "Oops." });
  });

  it("an older task finishing late doesn't send a newer one home", async () => {
    const first = deferred<void>();
    const second = deferred<void>();
    const a = document.createElement("div");
    const b = document.createElement("div");
    const runA = withAgent(a, lines, () => first.promise);
    const runB = withAgent(b, lines, () => second.promise);

    await act(async () => first.resolve());
    await runA;
    act(() => vi.advanceTimersByTime(AGENT_LINGER_MS * 2));
    expect(useAgentStore.getState().target).toBe(b);
    expect(useAgentStore.getState().mood).toBe("thinking");

    await act(async () => second.resolve());
    await runB;
    expect(useAgentStore.getState().mood).toBe("happy");
  });

  it("guides the tour, cheers if it was finished, and ignores endGuide otherwise", () => {
    const step = document.createElement("div");
    useAgentStore.getState().endGuide(true);
    expect(useAgentStore.getState().mode).toBe("home");

    useAgentStore.getState().guide(step, "wave");
    expect(useAgentStore.getState().target).toBe(step);
    expect(useAgentStore.getState()).toMatchObject({ mode: "guide", mood: "wave" });

    useAgentStore.getState().endGuide(true);
    expect(useAgentStore.getState().target).toBe(step);
    expect(useAgentStore.getState().mood).toBe("happy");
    act(() => vi.advanceTimersByTime(AGENT_LINGER_MS));
    expect(useAgentStore.getState().mode).toBe("home");

    useAgentStore.getState().guide(step);
    useAgentStore.getState().endGuide(false);
    expect(useAgentStore.getState()).toMatchObject({ mode: "home", target: null });
  });

  it("keeps one entry per action id", () => {
    const run = () => {};
    const { addActions, removeActions } = useAgentStore.getState();
    addActions([{ id: "a", label: "One", run }]);
    addActions([
      { id: "a", label: "One again", run },
      { id: "b", label: "Two", run },
    ]);
    expect(useAgentStore.getState().actions.map((a) => a.label)).toEqual(["One again", "Two"]);
    removeActions(["a", "b"]);
    expect(useAgentStore.getState().actions).toEqual([]);
  });
});
