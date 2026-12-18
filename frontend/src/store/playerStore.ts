import { create } from "zustand";

interface PlayerState {
  /** Where the lesson's YouTube player is, in whole seconds; null until it has reported. */
  currentTime: number | null;
  setCurrentTime: (seconds: number | null) => void;
}

/** The embedded player's position, reported by `hooks/usePlayerClock.ts`. */
export const usePlayerStore = create<PlayerState>((set) => ({
  currentTime: null,
  setCurrentTime: (seconds) => set({ currentTime: seconds }),
}));
