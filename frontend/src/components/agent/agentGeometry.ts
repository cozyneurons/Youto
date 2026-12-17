/** Pure geometry for the AI mascot: where it sits, and where its eyes look. */

export interface Point {
  x: number;
  y: number;
}

export interface Rect {
  top: number;
  left: number;
  width: number;
  height: number;
}

/** Distance from the bottom-right corner of the screen to the mascot's resting spot. */
export interface HomeSpot {
  right: number;
  bottom: number;
}

export const DEFAULT_HOME: HomeSpot = { right: 24, bottom: 24 };
/** Smallest gap between the mascot and the edge of the screen. */
export const EDGE = 8;
/** Space between the mascot and the element it flies to. */
export const GAP = 10;

/** The eyes live inside the face screen; this is how far (in SVG units) they may wander. */
export const PUPIL_MAX = { x: 6, y: 5 };

export function clamp(value: number, min: number, max: number): number {
  return Math.min(Math.max(value, min), Math.max(min, max));
}

/** Keeps a mascot of `size` px fully on screen. */
export function clampToViewport(p: Point, size: number, vw: number, vh: number): Point {
  return {
    x: clamp(p.x, EDGE, vw - size - EDGE),
    y: clamp(p.y, EDGE, vh - size - EDGE),
  };
}

/** Top-left corner of the mascot when it rests at `home`. */
export function homeToPoint(home: HomeSpot, size: number, vw: number, vh: number): Point {
  return clampToViewport({ x: vw - home.right - size, y: vh - home.bottom - size }, size, vw, vh);
}

/** The resting spot for a mascot dragged to `p` (top-left corner). */
export function pointToHome(p: Point, size: number, vw: number, vh: number): HomeSpot {
  const c = clampToViewport(p, size, vw, vh);
  return { right: Math.round(vw - c.x - size), bottom: Math.round(vh - c.y - size) };
}

/**
 * Where the mascot perches next to an element: to its right, else its left, else sitting on
 * its top edge, else under it. Each spot may slide along the element to stay on screen (a
 * navbar link is shorter than the mascot; a hero is as wide as the screen). The first spot that is fully on screen wins; if
 * none is, the right-hand spot is pulled onto the screen.
 */
export function placeBeside(rect: Rect, size: number, vw: number, vh: number): Point {
  const midY = clamp(rect.top + rect.height / 2 - size / 2, EDGE, vh - size - EDGE);
  const right = rect.left + rect.width;
  const bottom = rect.top + rect.height;
  const candidates: Point[] = [
    { x: right + GAP, y: midY },
    { x: rect.left - GAP - size, y: midY },
    { x: clamp(right - size * 0.9, EDGE, vw - size - EDGE), y: rect.top - size - GAP / 2 },
    { x: clamp(right - size, EDGE, vw - size - EDGE), y: bottom + GAP },
  ];
  const fits = (p: Point) =>
    p.x >= EDGE && p.y >= EDGE && p.x + size <= vw - EDGE && p.y + size <= vh - EDGE;
  return candidates.find(fits) ?? clampToViewport(candidates[0], size, vw, vh);
}

/**
 * How far an eye should move towards `target`. Both points are in the mascot's SVG units
 * (its viewBox is 100 wide). Far away, the eye goes to the edge of its range; close to the
 * face it moves less, so the gaze doesn't snap around under the cursor.
 */
export function pupilOffset(eye: Point, target: Point): Point {
  const vx = target.x - eye.x;
  const vy = target.y - eye.y;
  const dist = Math.hypot(vx, vy);
  if (dist < 0.5) return { x: 0, y: 0 };
  const reach = Math.min(1, dist / 60);
  return {
    x: (vx / dist) * PUPIL_MAX.x * reach,
    y: (vy / dist) * PUPIL_MAX.y * reach,
  };
}
