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
    <div className="border-t border-rule bg-paper-alt px-2.5 pb-2.5 pt-2">
      <div className="mb-2 flex flex-wrap gap-1.5" role="group" aria-label="త్వరిత ఎంపికలు">
        {SHORTCUTS.map((s) => (
          <button
            key={s.action}
            type="button"
            disabled={disabled || recording}
            onClick={() => onButton(s)}
            lang="te"
            className="shrink-0 rounded-full border border-brand/25 bg-white px-2.5 py-1 text-[12.5px] font-medium text-brand hover:border-brand/60 hover:bg-bubble-me/60 focus-visible:outline-2 focus-visible:outline-brand disabled:opacity-50"
          >
            {s.label}
          </button>
        ))}
      </div>

      {denied && (
        <p className="mb-1.5 rounded border border-haldi/30 bg-haldi-wash px-2.5 py-1.5 text-xs text-haldi" role="alert" lang="te">
          మైక్ అనుమతి ఇవ్వలేదు. బ్రౌజర్ సెట్టింగ్స్‌లో మైక్రోఫోన్ అనుమతించండి, లేదా టైప్ చేయండి.
        </p>
      )}

      {recording ? (
        <div className="flex items-center gap-2">
          <button type="button" onClick={() => stop(true)} aria-label="రికార్డింగ్ రద్దు చేయండి" className={`${ROUND} border border-rule bg-white text-kumkuma`}>
            <Trash2 className="size-5" aria-hidden />
          </button>
          <div className="flex h-12 flex-1 items-center gap-2 rounded-full border border-kumkuma/30 bg-white px-4" role="status" lang="te">
            <span className="size-2.5 animate-pulse rounded-full bg-kumkuma" aria-hidden />
            <span className="text-sm font-medium text-ink">మాట్లాడండి…</span>
            <span className="ml-auto text-sm tabular-nums text-ink-muted">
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
          <button type="button" disabled={disabled} onClick={() => photo.current?.click()} aria-label="బిల్లు ఫోటో పంపండి" className={`${ROUND} border border-rule bg-white text-ink-muted hover:text-ink`}>
            <Camera className="size-5" aria-hidden />
          </button>
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="మెసేజ్ టైప్ చేయండి"
            aria-label="మెసేజ్"
            lang="te"
            maxLength={2000}
            className="h-12 min-w-0 flex-1 rounded-full border border-rule bg-white px-4 text-[15px] text-ink outline-none placeholder:text-ink-muted/75 focus-visible:border-brand focus-visible:ring-2 focus-visible:ring-brand/20"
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
