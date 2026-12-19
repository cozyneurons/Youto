import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Dialog, Heading, Modal, ModalOverlay } from "react-aria-components";
import { useAgentStore } from "../../store/agentStore";
import { useUIStore } from "../../store/uiStore";
import { ls } from "../../utils/localStorage";
import { hasSeenTour, markTourSeen } from "../../utils/tourStorage";
import { TOUR_STEPS, type TourStep } from "./tourSteps";

/** Space between the highlighted element and its dotted outline, in px. */
const PAD = 8;
/** Gap between the outline and the tip card, and the card's margin from the screen edge. */
const GAP = 16;
const CARD_WIDTH = 360;
/** Below this width the tip card sits at the bottom of the screen. */
const MOBILE_BREAKPOINT = 640;
/** Wait for the page to settle before offering the tour on a first visit. */
const OFFER_DELAY_MS = 700;

interface Box {
  top: number;
  left: number;
  width: number;
  height: number;
}

interface ResolvedStep extends TourStep {
  el: HTMLElement;
}

function findTarget(target: string): HTMLElement | null {
  const el = document.querySelector<HTMLElement>(`[data-tour="${target}"]`);
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return r.width > 0 || r.height > 0 ? el : null;
}

function resolveSteps(): ResolvedStep[] {
  return TOUR_STEPS.flatMap((step) => {
    const el = findTarget(step.target);
    return el ? [{ ...step, el }] : [];
  });
}

function paddedBox(el: HTMLElement): Box {
  const r = el.getBoundingClientRect();
  return {
    top: r.top - PAD,
    left: r.left - PAD,
    width: r.width + PAD * 2,
    height: r.height + PAD * 2,
  };
}

function prefersReducedMotion(): boolean {
  return typeof window.matchMedia === "function"
    ? window.matchMedia("(prefers-reduced-motion: reduce)").matches
    : false;
}

/** An even-odd clip path that covers the screen except for a hole over `box`. */
function holeClipPath(box: Box, vw: number, vh: number): string {
  const { top, left, width, height } = box;
  return `path(evenodd, "M0 0 H${vw} V${vh} H0 Z M${left} ${top} h${width} v${height} h${-width} Z")`;
}

/** Where the tip card goes: under the highlight if it fits, else above, else pinned. */
function cardPosition(box: Box, cardHeight: number, vw: number, vh: number) {
  const width = Math.min(CARD_WIDTH, vw - GAP * 2);
  const left = Math.min(Math.max(box.left, GAP), vw - width - GAP);
  const below = box.top + box.height + GAP;
  if (below + cardHeight <= vh - GAP) return { top: below, left, width };
  const above = box.top - GAP - cardHeight;
  if (above >= GAP) return { top: above, left, width };
  return { top: Math.max(GAP, vh - cardHeight - GAP), left, width };
}

/**
 * Guided tour of the home page. The page is dimmed and blurred except for one element,
 * which gets a dotted outline, and the AI mascot flies over to sit beside it; a tip card says
 * "Step N/M" with Back, Next and Skip. A first-time, signed-out visitor is asked once whether they want it (the
 * question is remembered in localStorage, so a refresh doesn't ask again); anyone can
 * replay it from the navbar's Tour button.
 */
export default function GuidedTour() {
  const isOpen = useUIStore((s) => s.tourOpen);
  const startTour = useUIStore((s) => s.startTour);
  const closeTour = useUIStore((s) => s.closeTour);

  const [offerOpen, setOfferOpen] = useState(false);
  const [offerEl, setOfferEl] = useState<HTMLElement | null>(null);
  const [steps, setSteps] = useState<ResolvedStep[]>([]);
  const [index, setIndex] = useState(0);
  const [box, setBox] = useState<Box | null>(null);
  const [viewport, setViewport] = useState({ vw: 0, vh: 0 });
  const [cardHeight, setCardHeight] = useState(200);
  const cardRef = useRef<HTMLDivElement>(null);
  const nextRef = useRef<HTMLButtonElement>(null);
  const returnFocusRef = useRef<HTMLElement | null>(null);

  // First visit by someone who isn't signed in: offer the tour, once ever.
  useEffect(() => {
    if (hasSeenTour() || ls.getToken()) return;
    const id = window.setTimeout(() => {
      if (ls.getToken()) return;
      markTourSeen();
      setOfferOpen(true);
    }, OFFER_DELAY_MS);
    return () => window.clearTimeout(id);
  }, []);

  const acceptOffer = () => {
    setOfferOpen(false);
    startTour();
  };

  /** Ends the tour; `completed` (Finish rather than Skip) makes the mascot cheer first. */
  const finish = useCallback(
    (completed = false) => {
      markTourSeen();
      closeTour();
      useAgentStore.getState().endGuide(completed);
    },
    [closeTour]
  );

  // Leaving the page (e.g. browser back) ends the tour so it doesn't reopen on return.
  useEffect(
    () => () => {
      closeTour();
      useAgentStore.getState().endGuide(false);
    },
    [closeTour]
  );

  // The mascot greets a first-time visitor beside the offer, and goes home if they say no.
  useEffect(() => {
    if (offerOpen && offerEl) useAgentStore.getState().guide(offerEl, "wave");
    else if (!offerOpen && !isOpen) useAgentStore.getState().endGuide(false);
  }, [offerOpen, offerEl, isOpen]);

  // Opening: find the steps that are on screen right now.
  useEffect(() => {
    if (!isOpen) return;
    const found = resolveSteps();
    if (found.length === 0) {
      finish();
      return;
    }
    returnFocusRef.current = document.activeElement as HTMLElement | null;
    setSteps(found);
    setIndex(0);
    return () => {
      returnFocusRef.current?.focus?.({ preventScroll: true });
    };
  }, [isOpen, finish]);

  const step = isOpen ? steps[index] : undefined;

  // The mascot replaces a pointer: it flies to each step's element and looks at it.
  useEffect(() => {
    if (step) useAgentStore.getState().guide(step.el);
  }, [step]);

  // Bring the step's element into view and follow it while the page scrolls or resizes.
  useEffect(() => {
    if (!step) return;
    step.el.scrollIntoView?.({
      block: "center",
      inline: "nearest",
      behavior: prefersReducedMotion() ? "auto" : "smooth",
    });
    let frame = 0;
    const measure = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        setBox(paddedBox(step.el));
        setViewport({ vw: window.innerWidth, vh: window.innerHeight });
      });
    };
    setBox(paddedBox(step.el));
    setViewport({ vw: window.innerWidth, vh: window.innerHeight });
    window.addEventListener("scroll", measure, true);
    window.addEventListener("resize", measure);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", measure, true);
      window.removeEventListener("resize", measure);
    };
  }, [step]);

  useLayoutEffect(() => {
    if (cardRef.current) setCardHeight(cardRef.current.offsetHeight || 200);
  }, [step, viewport.vw]);

  useEffect(() => {
    if (step) nextRef.current?.focus({ preventScroll: true });
  }, [step]);

  const last = index === steps.length - 1;
  const next = useCallback(() => {
    if (last) finish(true);
    else setIndex((i) => i + 1);
  }, [last, finish]);
  const back = useCallback(() => setIndex((i) => Math.max(0, i - 1)), []);

  // Keyboard: Esc skips, arrows move, Tab stays inside the tip card.
  useEffect(() => {
    if (!step) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        finish();
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        next();
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        back();
      } else if (e.key === "Tab" && cardRef.current) {
        const items = Array.from(
          cardRef.current.querySelectorAll<HTMLButtonElement>("button:not([disabled])")
        );
        if (items.length === 0) return;
        const first = items[0];
        const end = items[items.length - 1];
        const active = document.activeElement;
        if (e.shiftKey && (active === first || !cardRef.current.contains(active))) {
          e.preventDefault();
          end.focus();
        } else if (!e.shiftKey && (active === end || !cardRef.current.contains(active))) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [step, next, back, finish]);

  if (!step || !box) {
    return (
      <ModalOverlay
        isOpen={offerOpen}
        onOpenChange={(open) => {
          if (!open) setOfferOpen(false);
        }}
        isDismissable
        className="fixed inset-0 z-[300] flex items-center justify-center bg-neo-ink/55 p-4 backdrop-blur-[3px]"
      >
        <Modal className="w-full max-w-[420px] outline-none">
          <Dialog
            ref={setOfferEl}
            className="relative rounded-[22px] border-3 border-neo-ink bg-neo-surface p-7 text-neo-ink shadow-neo-lg outline-none"
          >
            <span
              aria-hidden="true"
              className="absolute -right-3 -top-4 rotate-6 rounded-full border-3 border-neo-ink bg-neo-yellow px-3 py-1 font-mono text-[0.7rem] font-medium uppercase tracking-[0.08em] shadow-neo"
            >
              1 minute
            </span>
            <p className="mb-2 font-mono text-xs uppercase tracking-[0.08em] text-neo-ink/70">
              First time here?
            </p>
            <Heading slot="title" className="text-2xl font-bold leading-tight tracking-[-0.03em]">
              Want a quick tour of Youto?
            </Heading>
            <p className="mt-3 text-[0.95rem] leading-relaxed text-neo-ink/80">
              I'm Youto's AI helper. I'll show you the {TOUR_STEPS.length} things worth knowing, one
              at a time. You can replay it later from the Tour button.
            </p>
            <div className="mt-6 flex flex-col gap-3 sm:flex-row">
              <button type="button" className="btn btn-primary flex-1" onClick={acceptOffer}>
                Show me around
              </button>
              <button type="button" className="btn flex-1" onClick={() => setOfferOpen(false)}>
                Not now
              </button>
            </div>
          </Dialog>
        </Modal>
      </ModalOverlay>
    );
  }

  const { vw, vh } = viewport;
  const isMobile = vw < MOBILE_BREAKPOINT;
  const card = cardPosition(box, cardHeight, vw, vh);
  const titleId = "guided-tour-title";
  const bodyId = "guided-tour-body";

  return createPortal(
    <div className="guided-tour" data-testid="guided-tour">
      {/* Catches clicks so the page can't be used (or left) mid-tour. */}
      <div aria-hidden="true" className="fixed inset-0 z-[300]" />
      {/* Dim + blur everything except the highlighted element. */}
      <div
        aria-hidden="true"
        className="fixed inset-0 z-[300] bg-neo-ink/55 backdrop-blur-[3px] transition-[clip-path] duration-300 motion-reduce:transition-none"
        style={{ clipPath: holeClipPath(box, vw, vh) }}
      />
      <div
        aria-hidden="true"
        className="pointer-events-none fixed z-[301] rounded-xl border-[3px] border-dashed border-neo-yellow shadow-[0_0_0_3px_#171717] transition-all duration-300 motion-reduce:transition-none"
        style={{ top: box.top, left: box.left, width: box.width, height: box.height }}
      />

      <div
        ref={cardRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={bodyId}
        className={`fixed z-[303] rounded-[22px] border-3 border-neo-ink bg-neo-surface p-5 text-neo-ink shadow-neo-md ${
          isMobile ? "inset-x-3 bottom-3" : ""
        }`}
        style={isMobile ? undefined : { top: card.top, left: card.left, width: card.width }}
      >
        <p className="font-mono text-xs font-medium uppercase tracking-[0.08em]">
          <span className="rounded-full border-2 border-neo-ink bg-neo-yellow px-2.5 py-0.5">
            Step {index + 1}/{steps.length}
          </span>
        </p>
        <h2 id={titleId} className="mt-3 text-xl font-bold leading-tight tracking-[-0.02em]">
          {step.title}
        </h2>
        <p id={bodyId} className="mt-2 text-[0.95rem] leading-relaxed text-neo-ink/80">
          {step.body}
        </p>
        <div className="mt-3 flex gap-1.5" aria-hidden="true">
          {steps.map((s, i) => (
            <span
              key={s.target}
              className={`h-2 rounded-full border-2 border-neo-ink ${
                i === index ? "w-6 bg-neo-purple" : "w-2 bg-neo-surface"
              }`}
            />
          ))}
        </div>
        <div className="mt-4 flex items-center justify-between gap-3">
          <button
            type="button"
            className="rounded-md px-1 text-sm font-semibold underline decoration-2 underline-offset-[3px] focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-neo-purple"
            onClick={() => finish()}
          >
            Skip tour
          </button>
          <div className="flex gap-2">
            <button type="button" className="btn btn-sm" onClick={back} disabled={index === 0}>
              Back
            </button>
            <button ref={nextRef} type="button" className="btn btn-primary btn-sm" onClick={next}>
              {last ? "Finish" : "Next"}
            </button>
          </div>
        </div>
      </div>
    </div>,
    document.body
  );
}
