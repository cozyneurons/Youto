import { act, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import AgentDock from "../components/agent/AgentDock";
import { placeBeside } from "../components/agent/agentGeometry";
import { useAgentActions } from "../hooks/useAgentActions";
import { useAgentStore } from "../store/agentStore";
import { useUIStore } from "../store/uiStore";
import { AGENT_SPOT_KEY } from "../utils/agentStorage";

// jsdom's window is 1024 × 768; the desktop mascot is 68 px and rests 24 px from the corner.
const SIZE = 68;
const HOME = { x: 1024 - 24 - SIZE, y: 768 - 24 - SIZE };

function dockPosition() {
  const m = screen.getByTestId("agent-dock").style.transform.match(/translate3d\((.+)px, (.+)px/);
  return m ? { x: Number(m[1]), y: Number(m[2]) } : null;
}

function Actions({ run }: { run: () => void }) {
  useAgentActions([{ id: "summary", label: "Summarise this video", run }]);
  return null;
}

function renderDock(path = "/", extra: React.ReactNode = null) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      {extra}
      <AgentDock />
    </MemoryRouter>
  );
}

beforeEach(() => {
  localStorage.clear();
  useAgentStore.setState({ actions: [] });
  useAgentStore.getState().goHome();
  useUIStore.setState({ tourOpen: false });
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("AgentDock", () => {
  it("rests in the bottom-right corner as a labelled button", () => {
    renderDock();
    expect(screen.getByRole("button", { name: "Youto AI helper" })).toBeInTheDocument();
    expect(dockPosition()).toEqual(HOME);
  });

  it("stays out of the way on the sign-in pages", () => {
    renderDock("/login");
    expect(screen.queryByRole("button", { name: "Youto AI helper" })).not.toBeInTheDocument();
  });

  it("offers the page's AI actions in its speech bubble", () => {
    const run = vi.fn();
    renderDock("/course/1/lesson/2", <Actions run={run} />);
    fireEvent.click(screen.getByRole("button", { name: "Youto AI helper" }));

    const bubble = screen.getByRole("dialog");
    expect(bubble).toHaveTextContent("What shall we do with this video?");
    fireEvent.click(screen.getByRole("button", { name: "Summarise this video" }));
    expect(run).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("explains itself where there's nothing to do, offers the tour at home, and Esc closes", () => {
    renderDock("/");
    const mascot = screen.getByRole("button", { name: "Youto AI helper" });
    fireEvent.click(mascot);
    expect(screen.getByRole("dialog")).toHaveTextContent("Open a video lesson");

    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(mascot).toHaveFocus();

    fireEvent.click(mascot);
    fireEvent.click(screen.getByRole("button", { name: "Take the tour" }));
    expect(useUIStore.getState().tourOpen).toBe(true);
  });

  it("moves with the arrow keys, remembers the spot, and can go back to its corner", () => {
    const { unmount } = renderDock();
    const mascot = screen.getByRole("button", { name: "Youto AI helper" });
    fireEvent.keyDown(mascot, { key: "ArrowLeft" });
    fireEvent.keyDown(mascot, { key: "ArrowUp", shiftKey: true });
    expect(dockPosition()).toEqual({ x: HOME.x - 24, y: HOME.y - 96 });
    expect(JSON.parse(localStorage.getItem(AGENT_SPOT_KEY)!)).toEqual({ right: 48, bottom: 120 });

    unmount();
    renderDock();
    expect(dockPosition()).toEqual({ x: HOME.x - 24, y: HOME.y - 96 });

    fireEvent.click(screen.getByRole("button", { name: "Youto AI helper" }));
    fireEvent.click(screen.getByRole("button", { name: "Back to my corner" }));
    expect(dockPosition()).toEqual(HOME);
    expect(localStorage.getItem(AGENT_SPOT_KEY)).toBeNull();
  });

  it("can be dragged, and a drag doesn't open the bubble", () => {
    renderDock();
    const mascot = screen.getByRole("button", { name: "Youto AI helper" });
    fireEvent.pointerDown(mascot, { button: 0, clientX: 950, clientY: 700, pointerId: 1 });
    fireEvent.pointerMove(mascot, { clientX: 750, clientY: 400, pointerId: 1 });
    fireEvent.pointerUp(mascot, { clientX: 750, clientY: 400, pointerId: 1 });
    fireEvent.click(mascot);

    expect(dockPosition()).toEqual({ x: HOME.x - 200, y: HOME.y - 300 });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(JSON.parse(localStorage.getItem(AGENT_SPOT_KEY)!)).toEqual({ right: 224, bottom: 324 });
  });

  it("flies next to the element an AI task is running at, says what it's doing, then returns", () => {
    vi.useFakeTimers();
    const button = document.createElement("button");
    document.body.appendChild(button);
    const rect = { top: 300, left: 200, width: 160, height: 40, right: 360, bottom: 340 };
    vi.spyOn(button, "getBoundingClientRect").mockReturnValue(rect as DOMRect);
    renderDock();

    let id = 0;
    act(() => {
      id = useAgentStore.getState().startTask(button, "Reading the video…");
    });
    const expected = placeBeside({ top: 292, left: 192, width: 176, height: 56 }, SIZE, 1024, 768);
    expect(dockPosition()).toEqual({ x: Math.round(expected.x), y: Math.round(expected.y) });
    expect(screen.getByRole("status")).toHaveTextContent("Reading the video…");

    act(() => useAgentStore.getState().finishTask(id, true, "Your summary is ready!"));
    expect(screen.getByRole("status")).toHaveTextContent("Your summary is ready!");
    act(() => vi.advanceTimersByTime(3000));
    expect(dockPosition()).toEqual(HOME);
    button.remove();
    vi.useRealTimers();
  });

  it("is decorative and can't be pressed while it leads the tour", () => {
    const step = document.createElement("div");
    document.body.appendChild(step);
    renderDock();
    act(() => useAgentStore.getState().guide(step));
    const dock = screen.getByTestId("agent-dock");
    expect(dock).toHaveAttribute("aria-hidden", "true");
    expect(dock.className).toContain("pointer-events-none");
    step.remove();
  });
});
