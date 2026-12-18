import { useRef } from "react";
import { useVideoPlayer } from "../../hooks/useVideoPlayer";
import { usePlayerClock } from "../../hooks/usePlayerClock";

interface Props {
  videoUrl: string | null;
  title: string;
}

export default function VideoPlayer({ videoUrl, title }: Props) {
  const { embedUrl } = useVideoPlayer(videoUrl);
  const frameRef = useRef<HTMLIFrameElement>(null);
  // Tracks where the video is, for "ask about this moment" in the AI tutor.
  usePlayerClock(frameRef, embedUrl);

  if (!embedUrl) {
    return (
      <div className="video-placeholder">
        <p>Video not available</p>
      </div>
    );
  }

  return (
    <div className="video-player-wrapper">
      <iframe
        ref={frameRef}
        id="yt-player"
        src={embedUrl}
        title={title}
        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
        allowFullScreen
        className="video-iframe"
      />
    </div>
  );
}
