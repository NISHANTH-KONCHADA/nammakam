import { PanelRightOpen } from "lucide-react";
import { useEffect, useRef } from "react";
import type { Recording } from "../hooks/useRecorder";
import type { Button, Message } from "../types";
import { Composer } from "./Composer";
import { MessageBubble } from "./MessageBubble";

type Props = {
  messages: Message[];
  sending: boolean;
  error: string | null;
  /** Ids of replies waiting to be read aloud; the first one plays. */
  playQueue: string[];
  onAudioDone: (id: string) => void;
  onText: (text: string) => void;
  onButton: (button: Button) => void;
  onVoice: (recording: Recording) => void;
  onPhoto: (file: File) => void;
  onRecordStart: () => void;
  onOpenPassport: () => void;
  onOpenPanel: () => void;
};

function Typing() {
  return (
    <li className="flex" aria-label="నమ్మకం రాస్తోంది" role="status">
      <div className="flex gap-1.5 rounded-xl bg-white px-3.5 py-3 ring-1 ring-black/5">
        {[0, 1, 2].map((i) => (
          <span key={i} className="typing-dot size-2 rounded-full bg-brand/60" style={{ animationDelay: `${i * 0.15}s` }} />
        ))}
      </div>
    </li>
  );
}

/** The founder's view: a WhatsApp-style conversation where voice comes first. */
export function Chat({ messages, sending, error, playQueue, onOpenPanel, onOpenPassport, onAudioDone, ...composer }: Props) {
  const end = useRef<HTMLDivElement>(null);
  const lastUser = messages.findLastIndex((m) => m.role === "user");

  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages.length, sending]);

  return (
    <section className="flex h-full flex-col overflow-hidden bg-wallpaper" aria-label="నమ్మకం చాట్">
      <header className="flex items-center gap-3 bg-brand px-4 py-3 text-white">
        <span className="grid size-10 place-items-center rounded-full border border-white/30 bg-brand-dark text-lg font-bold" aria-hidden lang="te">
          న
        </span>
        <div className="min-w-0 flex-1">
          <h1 className="text-base font-semibold leading-tight tracking-[-0.01em]" lang="te">
            నమ్మకం
          </h1>
          <p className="truncate text-xs text-white/80" lang="te">
            మీ వ్యాపార తోడు
          </p>
        </div>
        <button
          type="button"
          onClick={onOpenPanel}
          aria-label="Open records panel"
          className="grid size-10 place-items-center rounded-full hover:bg-white/15 focus-visible:outline-2 focus-visible:outline-white lg:hidden"
        >
          <PanelRightOpen className="size-5" aria-hidden />
        </button>
      </header>

      <ol className="flex-1 space-y-2.5 overflow-y-auto px-3 py-3.5" aria-live="polite">
        {messages.map((message, i) => (
          <MessageBubble
            key={message.id}
            message={message}
            buttonsEnabled={!sending && i > lastUser}
            autoPlay={playQueue[0] === message.id}
            onAudioDone={onAudioDone}
            onButton={composer.onButton}
            onOpenPassport={onOpenPassport}
          />
        ))}
        {sending && <Typing />}
        <div ref={end} />
      </ol>

      {error && (
        <p className="border-t border-kumkuma/20 bg-[#fbeee9] px-3 py-2 text-center text-xs font-medium text-kumkuma" role="alert" lang="te">
          {error}
        </p>
      )}
      <Composer disabled={sending} {...composer} />
    </section>
  );
}
