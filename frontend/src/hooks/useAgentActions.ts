import { useEffect, useRef } from "react";
import { useAgentStore, type AgentAction } from "../store/agentStore";

/**
 * Offers `actions` in the AI mascot's speech bubble while the calling component is on screen.
 * The latest `run` is always called, so callers can pass inline functions.
 */
export function useAgentActions(actions: AgentAction[]): void {
  const latest = useRef(actions);
  useEffect(() => {
    latest.current = actions;
  });

  const signature = actions.map((a) => `${a.id}\u0000${a.label}`).join("\u0001");
  useEffect(() => {
    const current = latest.current;
    const ids = current.map((a) => a.id);
    useAgentStore.getState().addActions(
      current.map((a) => ({
        id: a.id,
        label: a.label,
        run: () => latest.current.find((x) => x.id === a.id)?.run(),
      }))
    );
    return () => useAgentStore.getState().removeActions(ids);
  }, [signature]);
}
