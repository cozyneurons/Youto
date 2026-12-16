import { create } from "zustand";
import type { GuestFeature } from "../types";

interface UIState {
  isLoading: boolean;
  error: string | null;
  currentPage: string;
  /** Set while the "sign up to keep going" prompt is open; `null` when it is closed. */
  signupPrompt: { feature: GuestFeature | null } | null;

  setLoading: (v: boolean) => void;
  setError: (msg: string | null) => void;
  setCurrentPage: (page: string) => void;
  openSignupPrompt: (feature?: string) => void;
  closeSignupPrompt: () => void;
}

const GUEST_FEATURES: readonly string[] = ["import", "summary", "recommendation"];

export const useUIStore = create<UIState>((set) => ({
  isLoading: false,
  error: null,
  currentPage: "",
  signupPrompt: null,

  setLoading: (v) => set({ isLoading: v }),
  setError: (msg) => set({ error: msg }),
  setCurrentPage: (page) => set({ currentPage: page }),
  openSignupPrompt: (feature) =>
    set({
      signupPrompt: {
        feature: feature && GUEST_FEATURES.includes(feature) ? (feature as GuestFeature) : null,
      },
    }),
  closeSignupPrompt: () => set({ signupPrompt: null }),
}));
