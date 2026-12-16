import { Camera, Mic, Send, Square, Trash2 } from "lucide-react";
import { type FormEvent, useRef, useState } from "react";
import { type Recording, useRecorder } from "../hooks/useRecorder";
import { seconds } from "../lib/format";
import type { Button } from "../types";

// Shortcuts for the things she can ask for; each maps to an intent the server handles without a model call.
const SHORTCUTS: Button[] = [
  { label: "📊 వ్యాపారం ఎలా ఉంది?", action: "menu:summary" },
  { label: "💰 బాకీలు", action: "menu:baaki" },
  { label: "📄 లోన్ కాగితాలు", action: "menu:passport" },
  { label: "🏛️ పథకాలు", action: "menu:schemes" },
  { label: "🏦 బ్యాంక్ రిహార్సల్", action: "menu:rehearsal" },
  { label: "🤝 అక్కతో మాట్లాడాలి", action: "menu:akka" },
];

type Props = {
  disabled: boolean;
  onText: (text: string) => void;
  onButton: (button: Button) => void;
  onVoice: (recording: Recording) => void;
  onPhoto: (file: File) => void;
  /** Called when recording starts, so any reply being read aloud can be paused. */
  onRecordStart: () => void;
};

const ROUND = "grid size-12 shrink-0 place-items-center rounded-full transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:opacity-50";

export function Composer({ disabled, onText, onButton, onVoice, onPhoto, onRecordStart }: Props) {
  const [text, setText] = useState("");
  const photo = useRef<HTMLInputElement>(null);
  const { recording, elapsed, denied, start, stop, maxSeconds } = useRecorder(onVoice);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const value = text.trim();
    if (!value || disabled) return;
    onText(value);
    setText("");
  };

  const record = () => {
    onRecordStart();
    void start();
  };

  return (
    <div className="border-t border-black/5 bg-stone-100 px-2 pb-2 pt-1.5">
      <div className="mb-1.5 flex gap-1.5 overflow-x-auto pb-1" role="group" aria-label="త్వరిత ఎంపికలు">
        {SHORTCUTS.map((s) => (
          <button
            key={s.action}
            type="button"
            disabled={disabled || recording}
            onClick={() => onButton(s)}
            lang="te"
            className="shrink-0 rounded-full border border-brand/30 bg-white px-3 py-1.5 text-[13px] text-brand-dark hover:bg-teal-50 focus-visible:outline-2 focus-visible:outline-brand disabled:opacity-50"
          >
            {s.label}
          </button>
        ))}
      </div>

      {denied && (
        <p className="mb-1 rounded bg-amber-100 px-2 py-1 text-xs text-amber-900" role="alert" lang="te">
          మైక్ అనుమతి ఇవ్వలేదు. బ్రౌజర్ సెట్టింగ్స్‌లో మైక్రోఫోన్ అనుమతించండి, లేదా టైప్ చేయండి.
        </p>
      )}

      {recording ? (
        <div className="flex items-center gap-2">
          <button type="button" onClick={() => stop(true)} aria-label="రికార్డింగ్ రద్దు చేయండి" className={`${ROUND} bg-white text-rose-600`}>
            <Trash2 className="size-5" aria-hidden />
          </button>
          <div className="flex h-12 flex-1 items-center gap-2 rounded-full bg-white px-4" role="status" lang="te">
            <span className="size-2.5 animate-pulse rounded-full bg-rose-600" aria-hidden />
            <span className="text-sm">మాట్లాడండి…</span>
            <span className="ml-auto text-sm tabular-nums text-stone-500">
              {seconds(elapsed)} / {seconds(maxSeconds)}
            </span>
          </div>
          <button type="button" onClick={() => stop()} aria-label="వాయిస్ మెసేజ్ పంపండి" className={`${ROUND} bg-brand text-white hover:bg-brand-dark`}>
            <Square className="size-5 fill-current" aria-hidden />
          </button>
        </div>
      ) : (
        <form onSubmit={submit} className="flex items-center gap-2">
          <input
            ref={photo}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) onPhoto(file);
              e.target.value = "";
            }}
          />
          <button type="button" disabled={disabled} onClick={() => photo.current?.click()} aria-label="బిల్లు ఫోటో పంపండి" className={`${ROUND} bg-white text-stone-600 hover:bg-stone-50`}>
            <Camera className="size-5" aria-hidden />
          </button>
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="మెసేజ్ టైప్ చేయండి"
            aria-label="మెసేజ్"
            lang="te"
            maxLength={2000}
            className="h-12 min-w-0 flex-1 rounded-full bg-white px-4 text-[15px] outline-none focus-visible:ring-2 focus-visible:ring-brand"
          />
          {text.trim() ? (
            <button type="submit" disabled={disabled} aria-label="పంపండి" className={`${ROUND} bg-brand text-white hover:bg-brand-dark`}>
              <Send className="size-5" aria-hidden />
            </button>
          ) : (
            <button type="button" disabled={disabled} onClick={record} aria-label="వాయిస్ మెసేజ్ రికార్డ్ చేయండి" className={`${ROUND} bg-brand text-white hover:bg-brand-dark`}>
              <Mic className="size-6" aria-hidden />
            </button>
          )}
        </form>
      )}
    </div>
  );
}
