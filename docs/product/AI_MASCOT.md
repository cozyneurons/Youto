# The AI mascot

Status: **built** (December 2026). It's the one visible face of Youto's AI: a small red robot that rests in the corner, watches your cursor, and flies to whichever AI feature is working. The wider plan for AI features is in [AI_AGENT.md](./AI_AGENT.md).

![The mascot's five moods: idle, wave, thinking, happy, sad](./img/ai-mascot-moods.png)

## Look
An original character, drawn as one inline SVG (`viewBox 0 0 100 100`), no image files or new dependencies.

- **Body**: a rounded square in Youto red `#d75d35` (the red of "Rabbit Hole" on the home page), 3.5 px ink outline, a white shine on the top left, a hard ink drop shadow like the rest of the neo-brutalist UI.
- **Face**: a cream screen (`#fffdf8`) with two big ink eyes, each with a white highlight, pink cheeks and a small mouth.
- **Antenna**: a yellow bulb with an ink play triangle, the Youto logo shape.
- **Arms and feet**: little stubs; the right arm waves.
- **Size**: 68 px on desktop, 56 px under 640 px wide.

| Mood | When | Face |
|---|---|---|
| `idle` | Resting, or showing a tour step | Smile; eyes follow the cursor (or the element it's showing); blinks every few seconds; gently floats |
| `wave` | Next to the first-visit tour offer | Idle face, right arm waves |
| `thinking` | An AI call is running | Flat mouth, eyes look around, the bulb glows, three thought dots pop in turn |
| `happy` | The AI call worked, or the tour was finished | `^ ^` eyes, open smile, waves and hops twice |
| `sad` | The AI call failed | Worried brows, small frown, a sweat drop, a slight droop |

## Where it is
- Bottom right on every page except log in, sign up, verify email, forgot password and reset password.
- It sits above the page and the navbar (z 150), under the sign-up prompt (z 200), and above the tour's dimmed layer while it's guiding (z 302).

## What it does
- **Eyes follow the cursor** anywhere on the page (on touch screens, the last tap). The eyes stay inside the face screen and move less when the cursor is right on top of it.
- **Drag it anywhere**. A press that moves less than 5 px counts as a click. Where you leave it is remembered per browser (`localStorage["youto_agent_spot_v1"]`, saved as the distance from the bottom-right corner, so it stays put when the window resizes). It's always kept on screen.
- **Click it** for a speech bubble:
  - On a lesson page it asks "What shall we do with this video?" with **Summarise this video** and, when the video has captions, **Write me a quiz** (or **Quiz me on this video** once a quiz exists).
  - Elsewhere it says what it can do. On the home page it also offers **Take the tour**.
  - **Back to my corner** appears once it has been moved.
- **Flies to AI features**. When an AI feature runs, from its own button or from the bubble, the mascot flies next to that button, thinks with a short line in a bubble ("Reading the video…", "Writing 10 questions…", "Searching YouTube for you…"), then cheers ("Your summary is ready!") or looks sorry ("I couldn't summarise this one."), and after 1.8 s flies back. If the page scrolls, it follows. If the button disappears (replaced by the result), it stays where the button was until it goes home.
  - Today: **Generate AI Summary** (lesson notes panel), **Generate quiz** / **New quiz** (lesson quiz card), **Find Best Course** (Discover).
- **Leads the guided tour** instead of the old yellow pointer: it waves beside the "Want a quick tour?" popup, flies to each step's element and looks at it, cheers "Have fun learning!" after **Finish**, and goes home straight away on **Skip** or **Not now**. See [GUIDED_TOUR.md](./GUIDED_TOUR.md).

Placement next to an element: to its right, else its left, else on top of it, else under it; the first spot that fits on screen wins (`placeBeside` in `agentGeometry.ts`).

## Accessibility
- A real button labelled "Youto AI helper", with a description that says it can be dragged or moved with the arrow keys.
- **Keyboard**: Enter or Space opens the bubble; Esc closes it and focus goes back to the mascot; the arrow keys move it 24 px (Shift: 96 px).
- What it's doing is announced through a polite live region (the same lines as its bubble).
- While it leads the tour it's hidden from screen readers and can't be clicked, since the tour card does the talking.
- **Reduced motion**: no floating, blinking, waving, hopping or flying; it jumps straight to the spot. The eyes still follow the cursor, which is small and user-driven.

## Code
| File | What |
|---|---|
| `frontend/src/components/agent/AgentMascot.tsx` | The SVG character, its moods and eye tracking (written to the DOM once per frame, no re-renders) |
| `frontend/src/components/agent/AgentDock.tsx` | The floating button: position, drag, keyboard, speech bubble, flights. Mounted once in `App.tsx` |
| `frontend/src/components/agent/agentGeometry.ts` | Pure maths: resting spot, placement beside an element, eye offsets |
| `frontend/src/store/agentStore.ts` | Zustand store (`mode`, `target`, `mood`, `message`, `actions`) and `withAgent()` |
| `frontend/src/hooks/useAgentActions.ts` | Lets a component offer actions in the bubble while it's on screen |
| `frontend/src/utils/agentStorage.ts` | The remembered spot |
| `frontend/src/styles/agent.css` | The animations |
| Tests | `src/__tests__/AgentDock.test.tsx`, `agentStore.test.ts`, `agentGeometry.test.ts`, plus mascot checks in `GuidedTour`, `NotesPanel` and `QuizPanel` tests |

## Adding a new AI feature
1. Wrap the AI call so the mascot flies to the button that started it:
   ```ts
   const result = await withAgent(
     event.currentTarget,
     { working: "Making flashcards…", done: "Flashcards ready!", failed: "I couldn't make them." },
     () => flashcardService.generate(lessonId)
   );
   ```
   `withAgent` passes the result (or the error) straight through, so existing error handling stays as it is.
2. To offer it in the speech bubble, call `useAgentActions([{ id: "lesson-flashcards", label: "Make flashcards", run }])` in the component that owns the feature. Pass `[]` when it isn't available (for example, no transcript).
3. Keep bubble lines short (under about 30 characters) and friendly, in the first person.

## Not done yet
- The AI_AGENT.md plan's side panel with a conversation per course. The bubble is the start of it; the tutor and study coach would add a chat there.
- A notification dot when the mascot has something new.
- A name. It's "Youto's AI helper" for now.
