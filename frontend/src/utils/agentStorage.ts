import { DEFAULT_HOME, type HomeSpot } from "../components/agent/agentGeometry";

/** Remembers, per browser, where the AI mascot was dragged to. */
export const AGENT_SPOT_KEY = "youto_agent_spot_v1";

export function loadAgentHome(): HomeSpot {
  try {
    const raw = localStorage.getItem(AGENT_SPOT_KEY);
    if (!raw) return DEFAULT_HOME;
    const parsed = JSON.parse(raw) as Partial<HomeSpot>;
    if (
      typeof parsed.right === "number" &&
      typeof parsed.bottom === "number" &&
      Number.isFinite(parsed.right) &&
      Number.isFinite(parsed.bottom)
    ) {
      return { right: Math.max(0, parsed.right), bottom: Math.max(0, parsed.bottom) };
    }
  } catch {
    // Blocked storage or a broken value: fall back to the corner.
  }
  return DEFAULT_HOME;
}

export function saveAgentHome(home: HomeSpot | null): void {
  try {
    if (home) localStorage.setItem(AGENT_SPOT_KEY, JSON.stringify(home));
    else localStorage.removeItem(AGENT_SPOT_KEY);
  } catch {
    // Nothing to do: the mascot just goes back to the corner next visit.
  }
}
