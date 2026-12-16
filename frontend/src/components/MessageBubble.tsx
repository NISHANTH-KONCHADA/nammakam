import { Landmark } from "lucide-react";
import { clock } from "../lib/format";
import type { Button, Message } from "../types";
import { AudioPlayer } from "./AudioPlayer";
import { CardView } from "./Cards";

type Props = {
  message: Message;
  /** Reply buttons work only on the newest message, as in WhatsApp. */
  buttonsEnabled: boolean;
  autoPlay: boolean;
  onAudioDone: (id: string) => void;
  onButton: (button: Button) => void;
  onOpenPassport: () => void;
};

export function MessageBubble({ message, buttonsEnabled, autoPlay, onAudioDone, onButton, onOpenPassport }: Props) {
  const mine = message.role === "user";
  const manager = message.persona === "manager";
  const tone = mine ? "bg-bubble-me" : manager ? "border-l-4 border-sky-600 bg-sky-50" : "bg-white";

  return (
    <li className={`flex flex-col ${mine ? "items-end" : "items-start"}`}>
      <div className={`max-w-[86%] rounded-lg px-2.5 pb-1 pt-2 text-[14.5px] shadow-sm ${tone}`} lang="te">
        {manager && (
          <div className="mb-1 flex items-center gap-1 text-xs font-semibold text-sky-800">
            <Landmark className="size-3.5" aria-hidden />
            బ్యాంక్ మేనేజర్
          </div>
        )}
        {mine && message.kind === "image" && message.media_url && (
          <img src={message.media_url} alt="పంపిన ఫోటో" className="mb-1 max-h-56 rounded-md" />
        )}
        {mine && message.kind === "audio" && message.media_url && (
          <AudioPlayer src={message.media_url} label="మీ వాయిస్ మెసేజ్" />
        )}
        {!mine && message.audio_url && (
          <div className="mb-1.5">
            <AudioPlayer
              src={message.audio_url}
              label={manager ? "బ్యాంక్ మేనేజర్ ప్రశ్న" : "నమ్మకం జవాబు"}
              autoPlay={autoPlay}
              onDone={() => onAudioDone(message.id)}
            />
          </div>
        )}
        {message.text && (
          <p className={`whitespace-pre-wrap break-words ${mine && message.kind === "audio" ? "mt-1 text-[13px] text-stone-600" : ""}`}>
            {message.text}
          </p>
        )}
        {message.cards.map((card, i) => (
          <CardView key={`${card.type}-${i}`} card={card} onOpenPassport={onOpenPassport} />
        ))}
        <div className="mt-0.5 text-right text-[10.5px] text-stone-500">{clock(message.created_at)}</div>
      </div>
      {message.buttons.length > 0 && (
        <div className="mt-1 flex max-w-[86%] flex-wrap gap-1.5">
          {message.buttons.map((button) => (
            <button
              key={button.action}
              type="button"
              disabled={!buttonsEnabled}
              onClick={() => onButton(button)}
              lang="te"
              className="min-h-10 rounded-lg bg-white px-3.5 py-1.5 text-sm font-medium text-brand shadow-sm transition hover:bg-teal-50 focus-visible:outline-2 focus-visible:outline-brand disabled:cursor-not-allowed disabled:text-stone-500 disabled:hover:bg-white"
            >
              {button.label}
            </button>
          ))}
        </div>
      )}
    </li>
  );
}
