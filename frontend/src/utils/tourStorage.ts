/** Remembers, per browser, that the first-visit guided tour was finished or skipped. */
export const TOUR_STORAGE_KEY = "youto_tour_v1_done";

export function hasSeenTour(): boolean {
  try {
    return localStorage.getItem(TOUR_STORAGE_KEY) === "1";
  } catch {
    // Storage blocked (private mode, cookies off): don't nag on every visit.
    return true;
  }
}

export function markTourSeen(): void {
  try {
    localStorage.setItem(TOUR_STORAGE_KEY, "1");
  } catch {
    // Nothing to do: the tour simply shows again next time.
  }
}
