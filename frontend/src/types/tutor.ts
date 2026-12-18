/** "user" is the learner's question, "assistant" the tutor's answer. */
export type TutorRole = "user" | "assistant";

export interface TutorMessage {
  id: number;
  role: TutorRole;
  content: string;
  /** The moment of the video (seconds) a question is about, if any. */
  at_seconds: number | null;
  /** On answers: false when the video had no transcript to base the answer on. */
  grounded: boolean | null;
  created_at: string | null;
}

/** A learner's saved chat with the AI tutor about one lesson. */
export interface TutorChat {
  /** Oldest first. */
  messages: TutorMessage[];
  /** Whether answers can use the video's transcript. */
  has_transcript: boolean;
}

/** What asking returns: the saved question and its answer. */
export interface TutorExchange {
  question: TutorMessage;
  answer: TutorMessage;
}
