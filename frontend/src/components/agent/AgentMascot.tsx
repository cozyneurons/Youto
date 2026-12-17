import { useEffect, useRef } from "react";
import type { AgentMood } from "../../store/agentStore";
import { pupilOffset, type Point } from "./agentGeometry";

/** Youto red (the "Rabbit Hole" headline on the home page) and its shades. */
export const AGENT_RED = "#d75d35";
const RED_DARK = "#a9431f";
const INK = "#171717";
const SCREEN = "#fffdf8";

/** Eye centres in SVG units (the viewBox is 100 × 100). */
const EYES: Point[] = [
  { x: 38, y: 51 },
  { x: 62, y: 51 },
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
 * Youto's AI mascot: a small red robot with a screen for a face and a play-button antenna.
 * Its eyes follow the cursor (or `lookAt`), it blinks, and its face changes with `mood`.
 * Purely decorative: the button around it carries the label.
 */
export default function AgentMascot({ mood = "idle", size = 64, lookAt = null, className }: Props) {
  const svgRef = useRef<SVGSVGElement>(null);
  const eyeRefs = useRef<(SVGGElement | null)[]>([]);
  const pointer = useRef<Point | null>(null);
  const lookAtRef = useRef(lookAt);
  const tracks = mood === "idle" || mood === "wave";
  const hasLookAt = lookAt !== null;

  useEffect(() => {
    lookAtRef.current = lookAt;
  }, [lookAt]);

  // Eye tracking: written straight to the DOM once per frame, so it never re-renders React.
  useEffect(() => {
    const eyes = eyeRefs.current;
    if (!tracks) {
      const rest = mood === "sad" ? "translate(0 2.5)" : "translate(0 0)";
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
      EYES.forEach((eye, i) => {
        const o = pupilOffset(eye, t);
        eyes[i]?.setAttribute("transform", `translate(${o.x.toFixed(2)} ${o.y.toFixed(2)})`);
      });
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
      <g className="agent-body">
        {/* Feet */}
        <rect
          x="29"
          y="80"
          width="15"
          height="11"
          rx="5.5"
          fill={RED_DARK}
          stroke={INK}
          strokeWidth="3"
        />
        <rect
          x="56"
          y="80"
          width="15"
          height="11"
          rx="5.5"
          fill={RED_DARK}
          stroke={INK}
          strokeWidth="3"
        />

        {/* Arms: the right one waves */}
        <ellipse cx="12" cy="60" rx="5.5" ry="9" fill={AGENT_RED} stroke={INK} strokeWidth="3" />
        <g className="agent-arm-right">
          <ellipse cx="88" cy="60" rx="5.5" ry="9" fill={AGENT_RED} stroke={INK} strokeWidth="3" />
        </g>

        {/* Antenna with a play-button bulb */}
        <line x1="50" y1="21" x2="50" y2="10" stroke={INK} strokeWidth="3" strokeLinecap="round" />
        <g className="agent-bulb">
          <circle cx="50" cy="7.5" r="6" fill="#ffd84d" stroke={INK} strokeWidth="3" />
          <path d="M48.2 5 L53.1 7.5 L48.2 10 Z" fill={INK} />
        </g>

        {/* Head */}
        <rect
          x="14"
          y="20"
          width="72"
          height="64"
          rx="24"
          fill={AGENT_RED}
          stroke={INK}
          strokeWidth="3.5"
        />
        <path
          d="M23 40 Q24 29 35 26"
          fill="none"
          stroke="#fff"
          strokeOpacity="0.55"
          strokeWidth="3.5"
          strokeLinecap="round"
        />

        {/* Face screen */}
        <rect
          x="23"
          y="33"
          width="54"
          height="38"
          rx="15"
          fill={SCREEN}
          stroke={INK}
          strokeWidth="3"
        />
        <ellipse cx="29.5" cy="62.5" rx="4" ry="2.6" fill="#ff9fca" />
        <ellipse cx="70.5" cy="62.5" rx="4" ry="2.6" fill="#ff9fca" />

        {/* Eyes */}
        {happy ? (
          <g fill="none" stroke={INK} strokeWidth="3.6" strokeLinecap="round">
            <path d="M32 53 Q38 44 44 53" />
            <path d="M56 53 Q62 44 68 53" />
          </g>
        ) : (
          <g className={thinking ? "agent-eyes-think" : undefined}>
            {EYES.map((eye, i) => (
              <g
                key={eye.x}
                ref={(el) => {
                  eyeRefs.current[i] = el;
                }}
                transform={sad ? "translate(0 2.5)" : "translate(0 0)"}
              >
                <g className="agent-blink">
                  <ellipse cx={eye.x} cy={eye.y} rx="6.2" ry="8.2" fill={INK} />
                  <circle cx={eye.x - 2} cy={eye.y - 3.2} r="2.1" fill="#fff" />
                </g>
              </g>
            ))}
          </g>
        )}
        {sad && (
          <g stroke={INK} strokeWidth="2.6" strokeLinecap="round">
            <path d="M32 44 L42 40.5" />
            <path d="M68 44 L58 40.5" />
          </g>
        )}

        {/* Mouth */}
        {happy ? (
          <path
            d="M43 60 Q50 70 57 60 Z"
            fill={INK}
            stroke={INK}
            strokeWidth="2"
            strokeLinejoin="round"
          />
        ) : sad ? (
          <path
            d="M45 66 Q50 61.5 55 66"
            fill="none"
            stroke={INK}
            strokeWidth="2.6"
            strokeLinecap="round"
          />
        ) : thinking ? (
          <path
            d="M46.5 64 H53.5"
            fill="none"
            stroke={INK}
            strokeWidth="2.6"
            strokeLinecap="round"
          />
        ) : (
          <path
            d="M45 62 Q50 66.5 55 62"
            fill="none"
            stroke={INK}
            strokeWidth="2.6"
            strokeLinecap="round"
          />
        )}
      </g>

      {/* Thinking dots and a worried sweat drop sit outside the body */}
      {thinking && (
        <g className="agent-dots" fill={SCREEN} stroke={INK} strokeWidth="2.4">
          <circle cx="86" cy="18" r="3.2" />
          <circle cx="94" cy="10" r="4" />
          <circle cx="104" cy="1" r="5" />
        </g>
      )}
      {sad && (
        <path
          d="M94 20 Q98.5 27.5 94 31 Q89.5 27.5 94 20 Z"
          fill="#8cbcff"
          stroke={INK}
          strokeWidth="2"
          strokeLinejoin="round"
        />
      )}
    </svg>
  );
}
