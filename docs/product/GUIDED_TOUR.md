# First-visit guided tour

A 7-step walkthrough of the home page that starts by itself on a visitor's first visit.

## How it looks
- The page is dimmed and blurred, except for one element, which gets a dotted yellow outline and a bouncing pointer at its corner.
- A tip card shows **Step N/7**, a title, one or two sentences, progress dots, and **Skip tour**, **Back** and **Next** (the last step says **Finish**).
- On screens narrower than 640 px the card sits at the bottom of the screen; on wider screens it sits under the element, or above it when there's no room.
- It uses the app's fixed neo palette, so it reads the same with Doomscroll mode on (dark) or off (light).

## Steps (`frontend/src/components/tour/tourSteps.ts`)
1. Hero: what Youto is.
2. Navbar **Dashboard**: your courses and progress.
3. Navbar **Discover**: AI picks a playlist for a topic.
4. Hero buttons: discover a course or try the demo (with the guest allowance).
5. **Doomscroll mode** toggle: dark and light look.
6. **Log in** button (or the avatar when signed in).
7. **Tour** button in the navbar: replay any time.

A step whose element isn't on screen is skipped, and the counter counts only the steps shown, so it may read "Step 1/6".

## Behaviour
- **Once per browser**: finishing or skipping sets `localStorage["youto_tour_v1_done"] = "1"`. If storage is blocked, the tour doesn't auto-start. Bump the key (`v2`) to show a changed tour to everyone again.
- **Replay**: the **Tour** (?) button in the navbar on every page goes home and starts it.
- **Keyboard**: Esc skips, Left/Right arrows move, Tab stays inside the card, focus starts on Next and returns where it was afterwards.
- **Reduced motion**: no bounce, no smooth scrolling, no transitions.
- While open, clicks on the page are blocked so the visitor can't wander off mid-tour.

## Code
- `components/tour/GuidedTour.tsx`: overlay, outline, pointer and card (no new dependency).
- `store/uiStore.ts`: `tourOpen`, `startTour`, `closeTour`.
- `utils/tourStorage.ts`: the "seen" flag.
- Elements are tagged with `data-tour="…"` in `HomePage.tsx` and `Navbar.tsx`.
- Tests: `src/__tests__/GuidedTour.test.tsx`.

## Adding a step
Add `data-tour="my-step"` to the element, then add `{ target: "my-step", title, body }` to `TOUR_STEPS`. Keep it to 7 or so steps.
