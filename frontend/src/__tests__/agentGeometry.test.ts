import { describe, expect, it } from "vitest";
import {
  EDGE,
  GAP,
  homeToPoint,
  placeBeside,
  pointToHome,
  pupilOffset,
  PUPIL_MAX,
} from "../components/agent/agentGeometry";

const VW = 1280;
const VH = 800;
const SIZE = 68;

describe("agent geometry", () => {
  it("rests bottom right and round-trips a dragged spot", () => {
    expect(homeToPoint({ right: 24, bottom: 24 }, SIZE, VW, VH)).toEqual({
      x: VW - 24 - SIZE,
      y: VH - 24 - SIZE,
    });
    const home = pointToHome({ x: 300, y: 200 }, SIZE, VW, VH);
    expect(homeToPoint(home, SIZE, VW, VH)).toEqual({ x: 300, y: 200 });
  });

  it("never rests off screen, even if the window shrank since it was dragged", () => {
    const p = homeToPoint({ right: 2000, bottom: 2000 }, SIZE, 390, 844);
    expect(p).toEqual({ x: EDGE, y: EDGE });
  });

  it("sits to the right of an element when there is room", () => {
    const p = placeBeside({ top: 300, left: 100, width: 200, height: 40 }, SIZE, VW, VH);
    expect(p).toEqual({ x: 300 + GAP, y: 320 - SIZE / 2 });
  });

  it("goes to the left of an element at the right edge", () => {
    const p = placeBeside({ top: 300, left: 1150, width: 120, height: 40 }, SIZE, VW, VH);
    expect(p.x).toBe(1150 - GAP - SIZE);
  });

  it("slides down beside a navbar link that is shorter than itself", () => {
    const p = placeBeside({ top: 8, left: 200, width: 100, height: 40 }, SIZE, VW, VH);
    expect(p).toEqual({ x: 300 + GAP, y: EDGE });
  });

  it("perches on top of an element as wide as the screen", () => {
    const p = placeBeside({ top: 400, left: 0, width: VW, height: 200 }, SIZE, VW, VH);
    expect(p.y).toBe(400 - SIZE - GAP / 2);
    expect(p.x + SIZE).toBeLessThanOrEqual(VW - EDGE);
  });

  it("moves the eyes towards the target, never past the edge of the face", () => {
    const right = pupilOffset({ x: 38, y: 51 }, { x: 5000, y: 51 });
    expect(right.x).toBeCloseTo(PUPIL_MAX.x);
    expect(right.y).toBeCloseTo(0);

    const upLeft = pupilOffset({ x: 38, y: 51 }, { x: -5000, y: -5000 });
    expect(upLeft.x).toBeLessThan(0);
    expect(upLeft.y).toBeLessThan(0);
    expect(Math.abs(upLeft.x)).toBeLessThanOrEqual(PUPIL_MAX.x);
    expect(Math.abs(upLeft.y)).toBeLessThanOrEqual(PUPIL_MAX.y);

    // Close to the face the eyes move less; right on top of the eye, not at all.
    const near = pupilOffset({ x: 38, y: 51 }, { x: 44, y: 51 });
    expect(near.x).toBeGreaterThan(0);
    expect(near.x).toBeLessThan(PUPIL_MAX.x);
    expect(pupilOffset({ x: 38, y: 51 }, { x: 38, y: 51 })).toEqual({ x: 0, y: 0 });
  });
});
