import { useEffect, useId, useRef, useState, type CSSProperties } from "react";
import { useLocation } from "react-router-dom";
import { useAgentStore } from "../../store/agentStore";
import { useUIStore } from "../../store/uiStore";
import { loadAgentHome, saveAgentHome } from "../../utils/agentStorage";
import AgentMascot from "./AgentMascot";
import {
  clamp,
  clampToViewport,
  DEFAULT_HOME,
  homeToPoint,
  placeBeside,
  pointToHome,
  type HomeSpot,
  type Point,
  type Rect,
} from "./agentGeometry";

/** Pages where the mascot stays out of the way (sign-in and account emails). */
const HIDDEN_ON = ["/login", "/signup", "/verify-email", "/forgot-password", "/reset-password"];
const MOBILE_BREAKPOINT = 640;
/** Pointer travel (px) before a press becomes a drag instead of a click. */
const DRAG_THRESHOLD = 5;
/** Arrow keys move the mascot this far (Shift: four times as far). */
const KEY_STEP = 24;
/** Same padding the tour's outline uses, so the mascot sits just outside it. */
const PAD = 8;
/** How long a flight takes; afterwards it follows its element (on scroll) without the bounce. */
const FLIGHT_MS = 700;

function measure(el: HTMLElement): Rect | null {
  if (!el.isConnected) return null;
  const r = el.getBoundingClientRect();
  if (r.width === 0 && r.height === 0) return null;
  return {
    top: r.top - PAD,
    left: r.left - PAD,
    width: r.width + PAD * 2,
    height: r.height + PAD * 2,
  };
}

function sameRect(a: Rect | null, b: Rect | null): boolean {
  if (!a || !b) return a === b;
  return a.top === b.top && a.left === b.left && a.width === b.width && a.height === b.height;
}

/**
 * The floating AI mascot. It rests bottom right (or wherever it was dragged), opens a speech
 * bubble with the page's AI actions when pressed, flies to an AI feature while it works, and
 * leads the guided tour. State lives in `store/agentStore.ts`.
 */
export default function AgentDock() {
  const { pathname } = useLocation();
  const mode = useAgentStore((s) => s.mode);
  const target = useAgentStore((s) => s.target);
  const mood = useAgentStore((s) => s.mood);
  const message = useAgentStore((s) => s.message);
  const actions = useAgentStore((s) => s.actions);
  const startTour = useUIStore((s) => s.startTour);

  const [viewport, setViewport] = useState(() => ({
    vw: window.innerWidth,
    vh: window.innerHeight,
  }));
  const [home, setHome] = useState<HomeSpot>(loadAgentHome);
  const [rect, setRect] = useState<Rect | null>(null);
  const [dragPos, setDragPos] = useState<Point | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const [tilt, setTilt] = useState<number | null>(null);
  const [inFlight, setInFlight] = useState(false);

  const buttonRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const drag = useRef<{ px: number; py: number; x: number; y: number; moved: boolean } | null>(
    null
  );
  const suppressClick = useRef(false);
  const lastPos = useRef<Point | null>(null);
  const tiltTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const hintId = useId();
  const menuTitleId = useId();

  useEffect(() => {
    const onResize = () => setViewport({ vw: window.innerWidth, vh: window.innerHeight });
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  // Follow the element it's sitting next to while the page scrolls, resizes or reflows. If the
  // element disappears (a button replaced by its result), it stays where it last was.
  useEffect(() => {
    if (!target) {
      setRect(null);
      return;
    }
    let frame = 0;
    const update = () => {
      const r = measure(target);
      if (r) setRect((prev) => (sameRect(prev, r) ? prev : r));
    };
    const onChange = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", onChange, true);
    window.addEventListener("resize", onChange);
    const timer = window.setInterval(update, 400);
    return () => {
      cancelAnimationFrame(frame);
      window.clearInterval(timer);
      window.removeEventListener("scroll", onChange, true);
      window.removeEventListener("resize", onChange);
    };
  }, [target]);

  // A new destination gets the bouncy flight; after that it tracks its element tightly.
  useEffect(() => {
    setInFlight(true);
    const t = window.setTimeout(() => setInFlight(false), FLIGHT_MS);
    return () => window.clearTimeout(t);
  }, [target, mode]);

  useEffect(() => setMenuOpen(false), [pathname, mode]);

  const { vw, vh } = viewport;
  const size = vw < MOBILE_BREAKPOINT ? 56 : 68;
  const away = mode !== "home" && target !== null && rect !== null;
  const pos =
    dragPos ?? (away && rect ? placeBeside(rect, size, vw, vh) : homeToPoint(home, size, vw, vh));
  const px = Math.round(pos.x);
  const py = Math.round(pos.y);

  // Lean into long flights.
  useEffect(() => {
    const prev = lastPos.current;
    lastPos.current = { x: px, y: py };
    if (!prev || drag.current) return;
    const dx = px - prev.x;
    if (Math.hypot(dx, py - prev.y) < 120) return;
    setTilt(clamp(dx / 25, -14, 14));
    if (tiltTimer.current) clearTimeout(tiltTimer.current);
    tiltTimer.current = setTimeout(() => setTilt(null), FLIGHT_MS - 200);
  }, [px, py]);
  useEffect(
    () => () => {
      if (tiltTimer.current) clearTimeout(tiltTimer.current);
    },
    []
  );

  // Speech bubble: close on Esc or a press outside; focus moves in, and back to the mascot.
  useEffect(() => {
    if (!menuOpen) return;
    menuRef.current?.querySelector<HTMLButtonElement>("button")?.focus();
    const onDown = (e: PointerEvent) => {
      const t = e.target as Node;
      if (menuRef.current?.contains(t) || buttonRef.current?.contains(t)) return;
      setMenuOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setMenuOpen(false);
      buttonRef.current?.focus();
    };
    document.addEventListener("pointerdown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("pointerdown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [menuOpen]);

  const moveHome = (next: HomeSpot | null) => {
    const spot = next ?? DEFAULT_HOME;
    setHome(spot);
    saveAgentHome(next);
  };

  const onPointerDown = (e: React.PointerEvent<HTMLButtonElement>) => {
    if (mode !== "home" || e.button !== 0) return;
    drag.current = { px: e.clientX, py: e.clientY, x: pos.x, y: pos.y, moved: false };
    e.currentTarget.setPointerCapture?.(e.pointerId);
  };
  const onPointerMove = (e: React.PointerEvent<HTMLButtonElement>) => {
    const d = drag.current;
    if (!d) return;
    const dx = e.clientX - d.px;
    const dy = e.clientY - d.py;
    if (!d.moved && Math.hypot(dx, dy) < DRAG_THRESHOLD) return;
    d.moved = true;
    setMenuOpen(false);
    setDragPos(clampToViewport({ x: d.x + dx, y: d.y + dy }, size, vw, vh));
  };
  const endDrag = (e: React.PointerEvent<HTMLButtonElement>) => {
    const d = drag.current;
    drag.current = null;
    if (!d?.moved) return;
    suppressClick.current = true;
    const dropped = clampToViewport(
      { x: d.x + e.clientX - d.px, y: d.y + e.clientY - d.py },
      size,
      vw,
      vh
    );
    lastPos.current = dropped;
    moveHome(pointToHome(dropped, size, vw, vh));
    setDragPos(null);
  };
  const onClick = () => {
    if (suppressClick.current) {
      suppressClick.current = false;
      return;
    }
    if (mode === "home") setMenuOpen((open) => !open);
  };
  const onKeyDown = (e: React.KeyboardEvent<HTMLButtonElement>) => {
    const step = e.shiftKey ? KEY_STEP * 4 : KEY_STEP;
    const delta: Record<string, Point> = {
      ArrowLeft: { x: -step, y: 0 },
      ArrowRight: { x: step, y: 0 },
      ArrowUp: { x: 0, y: -step },
      ArrowDown: { x: 0, y: step },
    };
    const d = delta[e.key];
    if (!d || mode !== "home") return;
    e.preventDefault();
    moveHome(pointToHome({ x: pos.x + d.x, y: pos.y + d.y }, size, vw, vh));
  };

  if (HIDDEN_ON.includes(pathname) && mode === "home") return null;

  const guiding = mode === "guide";
  const moved = home.right !== DEFAULT_HOME.right || home.bottom !== DEFAULT_HOME.bottom;
  const onRight = pos.x + size / 2 > vw / 2;
  const sideClass = onRight ? "right-0" : "left-0";
  const lookAt =
    away && rect ? { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 } : null;
  const showSay = !!message && mode !== "home" && !menuOpen;
  const menuWidth = Math.min(272, vw - 16);
  const onHomePage = pathname === "/";

  const transition = dragPos
    ? ""
    : inFlight
      ? "transition-transform duration-700 ease-[cubic-bezier(0.34,1.36,0.64,1)]"
      : "transition-transform duration-150 ease-out";

  return (
    <div
      data-testid="agent-dock"
      data-mode={mode}
      aria-hidden={guiding || undefined}
      className={`fixed left-0 top-0 motion-reduce:transition-none ${transition} ${
        guiding ? "pointer-events-none z-[302]" : "z-[150]"
      } ${tilt !== null ? "agent-flying" : ""}`}
      style={
        {
          width: size,
          height: size,
          transform: `translate3d(${px}px, ${py}px, 0)`,
          "--agent-tilt": `${tilt ?? 0}deg`,
        } as CSSProperties
      }
    >
      <div className="agent-flight h-full w-full">
        <button
          ref={buttonRef}
          type="button"
          data-agent-button
          aria-label="Youto AI helper"
          aria-describedby={hintId}
          aria-expanded={menuOpen}
          aria-haspopup="dialog"
          tabIndex={guiding ? -1 : 0}
          className={`block h-full w-full touch-none select-none rounded-full bg-transparent p-0 focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-neo-purple ${
            mode === "home" ? (dragPos ? "cursor-grabbing" : "cursor-grab") : "cursor-default"
          }`}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={endDrag}
          onPointerCancel={endDrag}
          onClick={onClick}
          onKeyDown={onKeyDown}
        >
          <AgentMascot mood={mood} size={size} lookAt={lookAt} />
        </button>
      </div>
      <span id={hintId} className="sr-only">
        Shows what the AI can do on this page. Drag it, or use the arrow keys, to move it.
      </span>

      {/* What it's doing right now, for screen readers too. */}
      <div role="status" aria-live="polite" className="sr-only">
        {mode === "home" ? "" : (message ?? "")}
      </div>
      {showSay && (
        <div
          aria-hidden="true"
          className={`agent-bubble pointer-events-none absolute ${sideClass} ${
            py > 90 ? "bottom-full mb-3" : "top-full mt-3"
          } w-max max-w-[220px] rounded-2xl border-3 border-neo-ink bg-neo-surface px-3 py-1.5 text-sm font-semibold leading-snug text-neo-ink shadow-neo`}
        >
          {message}
        </div>
      )}

      {menuOpen && (
        <div
          ref={menuRef}
          role="dialog"
          aria-labelledby={menuTitleId}
          className={`agent-bubble absolute ${sideClass} ${
            py > 280 ? "bottom-full mb-4" : "top-full mt-4"
          } rounded-[20px] border-3 border-neo-ink bg-neo-surface p-4 text-neo-ink shadow-neo-md`}
          style={{ width: menuWidth }}
        >
          <p className="font-mono text-[0.68rem] font-medium uppercase tracking-[0.08em] text-neo-ink/60">
            Youto AI
          </p>
          <p id={menuTitleId} className="mt-1 text-base font-bold leading-snug">
            {actions.length > 0
              ? "What shall we do with this video?"
              : "Hi! I'm Youto's AI helper."}
          </p>
          {actions.length > 0 ? (
            <ul className="mt-3 flex flex-col gap-2">
              {actions.map((a) => (
                <li key={a.id}>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm w-full"
                    onClick={() => {
                      setMenuOpen(false);
                      a.run();
                    }}
                  >
                    {a.label}
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-1.5 text-sm leading-relaxed text-neo-ink/75">
              Open a video lesson and I'll answer your questions about it, summarise it or quiz you
              on it. On Discover, I find a playlist for any topic.
            </p>
          )}
          {(onHomePage || moved) && (
            <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1.5">
              {onHomePage && (
                <button
                  type="button"
                  className="rounded-md px-0.5 text-sm font-semibold underline decoration-2 underline-offset-[3px] focus-visible:outline focus-visible:outline-4 focus-visible:outline-neo-purple"
                  onClick={() => {
                    setMenuOpen(false);
                    startTour();
                  }}
                >
                  Take the tour
                </button>
              )}
              {moved && (
                <button
                  type="button"
                  className="rounded-md px-0.5 text-sm font-semibold underline decoration-2 underline-offset-[3px] focus-visible:outline focus-visible:outline-4 focus-visible:outline-neo-purple"
                  onClick={() => {
                    setMenuOpen(false);
                    moveHome(null);
                    buttonRef.current?.focus();
                  }}
                >
                  Back to my corner
                </button>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
