import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import GuidedTour from "../components/tour/GuidedTour";
import { TOUR_STEPS } from "../components/tour/tourSteps";
import { useUIStore } from "../store/uiStore";
import { TOUR_STORAGE_KEY } from "../utils/tourStorage";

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
  HTMLElement.prototype.getBoundingClientRect = function () {
    return { top: 100, left: 40, width: 120, height: 40, right: 160, bottom: 140 } as DOMRect;
  };
});

afterEach(() => {
  HTMLElement.prototype.getBoundingClientRect = realRect;
  vi.useRealTimers();
});

describe("GuidedTour", () => {
  it("starts by itself on a first visit and walks through all 7 steps", () => {
    vi.useFakeTimers();
    render(
      <>
        <Targets />
        <GuidedTour />
      </>
    );
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    act(() => vi.advanceTimersByTime(1000));

    expect(screen.getByRole("dialog")).toHaveTextContent("Step 1/7");
    expect(screen.getByText("Welcome to Youto")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Back" })).toBeDisabled();

    for (let i = 2; i <= 7; i++) {
      fireEvent.click(screen.getByRole("button", { name: "Next" }));
      expect(screen.getByRole("dialog")).toHaveTextContent(`Step ${i}/7`);
    }
    fireEvent.click(screen.getByRole("button", { name: "Back" }));
    expect(screen.getByRole("dialog")).toHaveTextContent("Step 6/7");
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    fireEvent.click(screen.getByRole("button", { name: "Finish" }));

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(localStorage.getItem(TOUR_STORAGE_KEY)).toBe("1");
  });

  it("doesn't start again once seen, but can be replayed", () => {
    vi.useFakeTimers();
    localStorage.setItem(TOUR_STORAGE_KEY, "1");
    render(
      <>
        <Targets />
        <GuidedTour />
      </>
    );
    act(() => vi.advanceTimersByTime(2000));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    act(() => useUIStore.getState().startTour());
    expect(screen.getByRole("dialog")).toHaveTextContent("Step 1/7");
  });

  it("skips with the Skip button or Escape and remembers it", () => {
    render(
      <>
        <Targets />
        <GuidedTour />
      </>
    );
    act(() => useUIStore.getState().startTour());
    fireEvent.click(screen.getByRole("button", { name: "Skip tour" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(localStorage.getItem(TOUR_STORAGE_KEY)).toBe("1");

    act(() => useUIStore.getState().startTour());
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("leaves out steps whose element isn't on the page", () => {
    render(
      <>
        <Targets skip={["hero-actions"]} />
        <GuidedTour />
      </>
    );
    act(() => useUIStore.getState().startTour());
    expect(screen.getByRole("dialog")).toHaveTextContent("Step 1/6");
  });
});
