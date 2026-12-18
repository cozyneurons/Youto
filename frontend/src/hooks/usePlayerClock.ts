import { useEffect, type RefObject } from "react";
import { usePlayerStore } from "../store/playerStore";
import { reportedTime, startListening } from "../utils/videoControl";

/** The embed may load after us; ask again this often until it answers… */
const HELLO_EVERY_MS = 1000;
/** …but not forever (a removed video never answers). */
const MAX_HELLOS = 15;

/**
 * Keeps `playerStore.currentTime` in step with the YouTube embed in `frameRef`, so features
 * such as the AI tutor know which moment of the video the learner is at.
 */
export function usePlayerClock(frameRef: RefObject<HTMLIFrameElement | null>, src: string | null) {
  useEffect(() => {
    const frame = frameRef.current;
    const { setCurrentTime } = usePlayerStore.getState();
    setCurrentTime(null);
    if (!frame || !src) return;

    let heard = false;
    let hellos = 0;
    const hello = () => {
      if (heard || hellos >= MAX_HELLOS) return;
      hellos += 1;
      startListening(frame);
    };
    const onMessage = (event: MessageEvent) => {
      const time = reportedTime(event, frame);
      if (time === null) return;
      heard = true;
      const seconds = Math.floor(time);
      if (usePlayerStore.getState().currentTime !== seconds) setCurrentTime(seconds);
    };
    window.addEventListener("message", onMessage);
    frame.addEventListener("load", hello);
    const timer = window.setInterval(hello, HELLO_EVERY_MS);
    hello();
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("message", onMessage);
      frame.removeEventListener("load", hello);
      setCurrentTime(null);
    };
  }, [frameRef, src]);
}
