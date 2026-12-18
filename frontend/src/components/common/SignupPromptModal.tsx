import { Dialog, Heading, Modal, ModalOverlay } from "react-aria-components";
import { useLeaveDemo } from "../../hooks/useDemo";
import { useUIStore } from "../../store/uiStore";
import type { GuestFeature } from "../../types";

const HEADLINES: Record<GuestFeature, string> = {
  import: "That was your free playlist import",
  summary: "That was your free AI summary",
  recommendation: "That was your free recommendation",
  quiz: "That was your free AI quiz",
  tutor: "Those were your free tutor questions",
};

/** Asks a demo visitor to sign up once a free feature is used up (403 guest_limit). */
export default function SignupPromptModal() {
  const prompt = useUIStore((s) => s.signupPrompt);
  const close = useUIStore((s) => s.closeSignupPrompt);
  const leaveDemo = useLeaveDemo();

  const headline = prompt?.feature ? HEADLINES[prompt.feature] : "You've reached the demo limit";

  return (
    <ModalOverlay
      isOpen={prompt !== null}
      onOpenChange={(open) => {
        if (!open) close();
      }}
      isDismissable
      className="fixed inset-0 z-[200] flex items-center justify-center bg-neo-ink/55 p-4"
    >
      <Modal className="w-full max-w-[440px] outline-none">
        <Dialog className="relative rounded-[22px] border-3 border-neo-ink bg-neo-surface p-7 shadow-neo-lg outline-none sm:p-8">
          <span
            aria-hidden="true"
            className="absolute -right-3 -top-4 rotate-6 rounded-full border-3 border-neo-ink bg-neo-green px-3 py-1 font-mono text-[0.7rem] font-medium uppercase tracking-[0.08em] shadow-neo"
          >
            It's free
          </span>
          <p className="mb-2 font-mono text-xs uppercase tracking-[0.08em] text-neo-ink/70">
            Demo limit reached
          </p>
          <Heading slot="title" className="text-2xl font-bold leading-tight tracking-[-0.03em]">
            {headline}
          </Heading>
          <p className="mt-3 text-[0.95rem] leading-relaxed text-neo-ink/80">
            Create a free account to keep going. Accounts get full access to playlist imports, AI
            summaries, quizzes, recommendations and notes.
          </p>
          <div className="mt-6 flex flex-col gap-3 sm:flex-row">
            <button
              type="button"
              className="btn btn-primary flex-1"
              onClick={() => leaveDemo("/signup")}
            >
              Sign up free
            </button>
            <button type="button" className="btn flex-1" onClick={() => leaveDemo("/login")}>
              Log in
            </button>
          </div>
          <button
            type="button"
            className="mx-auto mt-5 block rounded-md px-2 text-sm font-semibold underline decoration-2 underline-offset-[3px] focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-neo-purple"
            onClick={close}
          >
            Not now
          </button>
        </Dialog>
      </Modal>
    </ModalOverlay>
  );
}
