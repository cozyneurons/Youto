import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import GuidedTour from "../components/tour/GuidedTour";
import { TOUR_STEPS } from "../components/tour/tourSteps";
import { useUIStore } from "../store/uiStore";
import { AGENT_LINGER_MS, useAgentStore } from "../store/agentStore";
import { TOUR_STORAGE_KEY } from "../utils/tourStorage";
import { ls } from "../utils/localStorage";
import homePageSource from "../pages/HomePage.tsx?raw";

/** Stand-ins for the elements the tour points at; jsdom gives them a real-looking box. */
function Targets({ skip = [] as string[] }) {
  return (
    <div>
      {TOUR_STEPS.filter((s) => !skip.includes(s.target)).map((s) => (
        <div key={s.target} data-tour={s.target}>
          {s.target}
        </div>
      ))}
    </div>
  );
}

const realRect = HTMLElement.prototype.getBoundingClientRect;

beforeEach(() => {
  localStorage.clear();
  useUIStore.setState({ tourOpen: false });
  useAgentStore.getState().goHome();
  HTMLElement.prototype.getBoundingClientRect = function () {
    return { top: 100, left: 40, width: 120, height: 40, right: 160, bottom: 140 } as DOMRect;
  };
});

afterEach(() => {
  HTMLElement.prototype.getBoundingClientRect = realRect;
  vi.useRealTimers();
});

describe("GuidedTour", () => {
  function renderTour(skip: string[] = []) {
    return render(
      <>
        <Targets skip={skip} />
        <GuidedTour />
      </>
    );
  }

  it("asks a first-time visitor once, then walks through all 6 steps", () => {
    vi.useFakeTimers();
    renderTour();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    act(() => vi.advanceTimersByTime(1000));

    expect(screen.getByRole("dialog")).toHaveTextContent("Want a quick tour of Youto?");
    // Asked once: a refresh won't ask again, whatever they answer.
    expect(localStorage.getItem(TOUR_STORAGE_KEY)).toBe("1");
    fireEvent.click(screen.getByRole("button", { name: "Show me around" }));

    expect(screen.getByRole("dialog")).toHaveTextContent("Step 1/6");
    expect(screen.getByText("Welcome to Youto")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Back" })).toBeDisabled();
    for (let i = 2; i <= 6; i++) {
      fireEvent.click(screen.getByRole("button", { name: "Next" }));
      expect(screen.getByRole("dialog")).toHaveTextContent(`Step ${i}/6`);
    }
    fireEvent.click(screen.getByRole("button", { name: "Back" }));
    expect(screen.getByRole("dialog")).toHaveTextContent("Step 5/6");
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    fireEvent.click(screen.getByRole("button", { name: "Finish" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("'Not now' closes the offer without starting the tour", () => {
    vi.useFakeTimers();
    renderTour();
    act(() => vi.advanceTimersByTime(1000));
    fireEvent.click(screen.getByRole("button", { name: "Not now" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(useUIStore.getState().tourOpen).toBe(false);
  });

  it("doesn't ask on a later visit or refresh, but can be replayed", () => {
    vi.useFakeTimers();
    localStorage.setItem(TOUR_STORAGE_KEY, "1");
    renderTour();
    act(() => vi.advanceTimersByTime(2000));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    act(() => useUIStore.getState().startTour());
    expect(screen.getByRole("dialog")).toHaveTextContent("Step 1/6");
  });

  it("doesn't ask signed-in users (members or demo guests)", () => {
    vi.useFakeTimers();
    ls.setToken("access-1");
    renderTour();
    act(() => vi.advanceTimersByTime(2000));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(localStorage.getItem(TOUR_STORAGE_KEY)).toBeNull();
  });

  it("skips with the Skip button or Escape", () => {
    renderTour();
    act(() => useUIStore.getState().startTour());
    fireEvent.click(screen.getByRole("button", { name: "Skip tour" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    act(() => useUIStore.getState().startTour());
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("sends the AI mascot to greet, then to each step, and home after", () => {
    vi.useFakeTimers();
    renderTour();
    act(() => vi.advanceTimersByTime(1000));
    const agent = () => useAgentStore.getState();
    // It waves beside the offer.
    expect(agent()).toMatchObject({ mode: "guide", mood: "wave" });
    expect(screen.getByRole("dialog").contains(agent().target)).toBe(true);

    fireEvent.click(screen.getByRole("button", { name: "Show me around" }));
    for (const [i, step] of TOUR_STEPS.entries()) {
      expect(agent().mode).toBe("guide");
      expect(agent().target).toHaveAttribute("data-tour", step.target);
      fireEvent.click(
        screen.getByRole("button", { name: i === TOUR_STEPS.length - 1 ? "Finish" : "Next" })
      );
    }
    // Finishing makes it cheer before flying home.
    expect(agent().mood).toBe("happy");
    act(() => vi.advanceTimersByTime(AGENT_LINGER_MS));
    expect(agent()).toMatchObject({ mode: "home", target: null });
  });

  it("sends the mascot straight home when the offer or the tour is turned down", () => {
    vi.useFakeTimers();
    renderTour();
    act(() => vi.advanceTimersByTime(1000));
    fireEvent.click(screen.getByRole("button", { name: "Not now" }));
    expect(useAgentStore.getState()).toMatchObject({ mode: "home", target: null });

    act(() => useUIStore.getState().startTour());
    expect(useAgentStore.getState().mode).toBe("guide");
    fireEvent.click(screen.getByRole("button", { name: "Skip tour" }));
    expect(useAgentStore.getState()).toMatchObject({ mode: "home", mood: "idle" });
  });

  it("leaves out steps whose element isn't on the page", () => {
    renderTour(["hero-actions"]);
    act(() => useUIStore.getState().startTour());
    expect(screen.getByRole("dialog")).toHaveTextContent("Step 1/5");
  });

  it("focuses the tip button and restores focus without scrolling", () => {
    render(
      <>
        <button type="button">Trigger</button>
        <Targets />
        <GuidedTour />
      </>
    );
    const trigger = screen.getByRole("button", { name: "Trigger" });
    trigger.focus();

    const focusSpy = vi.spyOn(HTMLElement.prototype, "focus");
    try {
      act(() => useUIStore.getState().startTour());
      focusSpy.mockClear();
      fireEvent.click(screen.getByRole("button", { name: "Next" }));
      const nextBtn = screen.getByRole("button", { name: "Next" });
      expect(focusSpy).toHaveBeenCalledWith({ preventScroll: true });
      expect(focusSpy.mock.instances[0]).toBe(nextBtn);

      focusSpy.mockClear();
      fireEvent.click(screen.getByRole("button", { name: "Skip tour" }));
      expect(focusSpy).toHaveBeenCalledWith({ preventScroll: true });
      expect(focusSpy.mock.instances[0]).toBe(trigger);
    } finally {
      focusSpy.mockRestore();
    }
  });

  it("keeps .hp2-hero from becoming a scroll container for scrollIntoView", () => {
    const heroRule = homePageSource.match(/\.hp2-hero\{[^}]*\}/)?.[0];
    expect(heroRule).toBeDefined();
    expect(heroRule).toContain("overflow:clip");
    expect(heroRule).not.toContain("overflow:hidden");
  });
});
