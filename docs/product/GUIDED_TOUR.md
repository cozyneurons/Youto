# First-visit guided tour

A 6-step walkthrough of the home page. A first-time, signed-out visitor is asked once whether they want it.

## How it looks
- **The offer**: on the very first visit, a popup asks "Want a quick tour of Youto?" with **Show me around** and **Not now**. The AI mascot flies over and wiggles hello beside it.
- The page is dimmed and blurred, except for one element, which gets a dotted yellow outline. The AI mascot flies to it, sits beside it and looks at it (it replaced the old yellow pointer). After **Finish** it cheers "Have fun learning!" and flies home; **Skip** and **Not now** send it home straight away. See [AI_MASCOT.md](./AI_MASCOT.md).
- A tip card shows **Step N/6**, a title, one or two sentences, progress dots, and **Skip tour**, **Back** and **Next** (the last step says **Finish**).
- On screens narrower than 640 px the card sits at the bottom of the screen; on wider screens it sits under the element, or above it when there's no room.

## Steps (`frontend/src/components/tour/tourSteps.ts`)
1. Hero: what Youto is.
2. Navbar **Dashboard**: your courses and progress.
3. Navbar **Discover**: AI picks a playlist for a topic.
4. Hero buttons: discover a course or try the demo (with the guest allowance).
5. **Log in** button (or the avatar when signed in).
6. **Tour** button in the navbar: replay any time.

A step whose element isn't on screen is skipped, and the counter counts only the steps shown, so it may read "Step 1/6".

## Behaviour
- **Asked once, only to newcomers**: the offer shows only when there's no saved sign-in (so members and demo guests never get it) and `localStorage["youto_tour_v1_done"]` isn't set. The flag is set the moment the offer appears, so a refresh never asks again, whatever the answer. Finishing or skipping the tour sets it too. If storage is blocked, nothing is offered. Bump the key (`v2`) to offer a changed tour to everyone again.
- **Limit**: "first time" means first time in this browser; a new browser or cleared site data counts as new.
- **Replay**: the **Tour** (?) button in the navbar on every page goes home and starts it.
- **Keyboard**: Esc skips, Left/Right arrows move, Tab stays inside the card, focus starts on Next and returns where it was afterwards.
- **Reduced motion**: no smooth scrolling and no transitions; the mascot jumps instead of flying.
- While open, clicks on the page are blocked so the visitor can't wander off mid-tour.

## Code
- `components/tour/GuidedTour.tsx`: overlay, outline and card (no new dependency). It moves the mascot with `useAgentStore().guide(el)` and `endGuide(finished)`.
- `store/uiStore.ts`: `tourOpen`, `startTour`, `closeTour`.
- `utils/tourStorage.ts`: the "seen" flag.
- Elements are tagged with `data-tour="…"` in `HomePage.tsx` and `Navbar.tsx`.
- Tests: `src/__tests__/GuidedTour.test.tsx`.

## Adding a step
Add `data-tour="my-step"` to the element, then add `{ target: "my-step", title, body }` to `TOUR_STEPS`. Keep it to 7 or so steps.
