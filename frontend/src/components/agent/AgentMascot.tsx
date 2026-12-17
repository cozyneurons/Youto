import { useEffect, useId, useRef } from "react";
import type { AgentMood } from "../../store/agentStore";
import { pupilOffset, type Point } from "./agentGeometry";

/** The site's purple (`neo-purple`) with a lighter and a darker shade for the sphere. */
export const AGENT_PURPLE = "#b99cff";
const PURPLE_LIGHT = "#d2bfff";
const PURPLE_DARK = "#907ac7";
const INK = "#171717";
const EYE = "#fffdf8";

/** Eye centres in SVG units (the viewBox is 100 × 100; the sphere is centred at 50, 50). */
const EYES: Point[] = [
  { x: 41, y: 45 },
  { x: 59, y: 45 },
];

interface Props {
  mood?: AgentMood;
  /** Rendered width and height in px. */
  size?: number;
  /** Screen point to look at instead of the cursor (e.g. the element it's showing). */
  lookAt?: Point | null;
  className?: string;
}

function prefersReducedMotion(): boolean {
  return typeof window.matchMedia === "function"
    ? window.matchMedia("(prefers-reduced-motion: reduce)").matches
    : false;
}

/**
 * Youto's AI mascot: a glossy purple sphere with two pill-shaped eyes. The eyes roam the whole
 * face to follow the cursor (or `lookAt`), it blinks, and the eyes change with `mood`.
 * Purely decorative: the button around it carries the label.
 */
export default function AgentMascot({ mood = "idle", size = 64, lookAt = null, className }: Props) {
  const svgRef = useRef<SVGSVGElement>(null);
  const eyeRefs = useRef<(SVGGElement | null)[]>([]);
  const pointer = useRef<Point | null>(null);
  const lookAtRef = useRef(lookAt);
  const gradientId = `agent-shade-${useId().replace(/:/g, "")}`;
  const tracks = mood === "idle" || mood === "wave";
  const hasLookAt = lookAt !== null;

  useEffect(() => {
    lookAtRef.current = lookAt;
  }, [lookAt]);

  // Eye tracking: written straight to the DOM once per frame, so it never re-renders React.
  useEffect(() => {
    const eyes = eyeRefs.current;
    if (!tracks) {
      const rest = mood === "sad" ? "translate(0 5)" : "translate(0 0)";
      eyes.forEach((g) => g?.setAttribute("transform", rest));
      return;
    }
    let frame = 0;
    let running = true;

    const aim = () => {
      const svg = svgRef.current;
      const target = lookAtRef.current ?? pointer.current;
      if (!svg || !target) return;
      const r = svg.getBoundingClientRect();
      if (r.width === 0) return;
      const scale = 100 / r.width;
      const t = { x: (target.x - r.left) * scale, y: (target.y - r.top) * scale };
      // Both eyes move together, aimed from the middle of the face, so they never cross.
      const o = pupilOffset({ x: 50, y: EYES[0].y }, t);
      const transform = `translate(${o.x.toFixed(2)} ${o.y.toFixed(2)})`;
      eyes.forEach((g) => g?.setAttribute("transform", transform));
    };
    const schedule = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(aim);
    };
    const onMove = (e: PointerEvent) => {
      pointer.current = { x: e.clientX, y: e.clientY };
      schedule();
    };
    // While looking at an element, keep aiming as the mascot (or the page) moves.
    const loop = () => {
      if (!running) return;
      aim();
      frame = requestAnimationFrame(loop);
    };

    window.addEventListener("pointermove", onMove, { passive: true });
    window.addEventListener("pointerdown", onMove, { passive: true });
    if (hasLookAt) frame = requestAnimationFrame(loop);
    else schedule();
    return () => {
      running = false;
      cancelAnimationFrame(frame);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerdown", onMove);
    };
    // The lookAt point itself is read through a ref; only whether there is one matters here.
  }, [tracks, hasLookAt, mood]);

  const still = prefersReducedMotion();
  const happy = mood === "happy";
  const sad = mood === "sad";
  const thinking = mood === "thinking";

  return (
    <svg
      ref={svgRef}
      aria-hidden="true"
      focusable="false"
      viewBox="0 0 100 100"
      width={size}
      height={size}
      overflow="visible"
      className={`agent-mascot agent-mood-${mood} ${still ? "" : "agent-animated"} ${className ?? ""}`}
      data-mood={mood}
    >
      <defs>
        <radialGradient id={gradientId} cx="36%" cy="30%" r="75%">
          <stop offset="0%" stopColor={PURPLE_LIGHT} />
          <stop offset="55%" stopColor={AGENT_PURPLE} />
          <stop offset="100%" stopColor={PURPLE_DARK} />
        </radialGradient>
      </defs>

      <g className="agent-body">
        {/* The sphere, with a soft gloss on the top left */}
        <circle
          cx="50"
          cy="50"
          r="44"
          fill={`url(#${gradientId})`}
          stroke={INK}
          strokeWidth="3.5"
        />
        <ellipse
          cx="33"
          cy="24"
          rx="11"
          ry="6.5"
          transform="rotate(-32 33 24)"
          fill="#fff"
          fillOpacity="0.4"
        />

        {/* Eyes */}
        {happy ? (
          <g fill="none" stroke={EYE} strokeWidth="5" strokeLinecap="round">
            <path d="M35 49 Q41 39 47 49" />
            <path d="M53 49 Q59 39 65 49" />
          </g>
        ) : (
          <g className={thinking ? "agent-eyes-think" : undefined}>
            {EYES.map((eye, i) => (
              <g
                key={eye.x}
                ref={(el) => {
                  eyeRefs.current[i] = el;
                }}
                transform={sad ? "translate(0 5)" : "translate(0 0)"}
              >
                <g className="agent-blink">
                  <rect
                    x={eye.x - 4.5}
                    y={eye.y - (sad ? 7 : 10)}
                    width="9"
                    height={sad ? 14 : 20}
                    rx="4.5"
                    fill={EYE}
                    transform={sad ? `rotate(${i === 0 ? 22 : -22} ${eye.x} ${eye.y})` : undefined}
                  />
                </g>
              </g>
            ))}
          </g>
        )}
      </g>

      {/* Thinking dots and a worried sweat drop sit outside the sphere */}
      {thinking && (
        <g className="agent-dots" fill={EYE} stroke={INK} strokeWidth="1.8">
          <circle cx="88" cy="16" r="3.2" />
          <circle cx="96" cy="7" r="4" />
          <circle cx="106" cy="-3" r="5" />
        </g>
      )}
      {sad && (
        <path
          d="M90 14 Q94.5 21.5 90 25 Q85.5 21.5 90 14 Z"
          fill="#8cbcff"
          stroke={INK}
          strokeWidth="2"
          strokeLinejoin="round"
        />
      )}
    </svg>
  );
}
