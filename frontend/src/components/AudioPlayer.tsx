import { Loader2, Pause, Play } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { seconds } from "../lib/format";

type Props = {
  src: string;
  label: string;
  /** Start playing as soon as this becomes true (used to read new replies aloud in order). */
  autoPlay?: boolean;
  /** Called when playback finishes or cannot start, so the next reply can play. */
  onDone?: () => void;
};

type Status = "idle" | "loading" | "playing" | "error";

/** Voice-note style player. Reply audio is generated on first request, so it shows a loading state. */
export function AudioPlayer({ src, label, autoPlay = false, onDone }: Props) {
  const audio = useRef<HTMLAudioElement>(null);
  const [status, setStatus] = useState<Status>("idle");
  const [position, setPosition] = useState(0);
  const [duration, setDuration] = useState(0);

  const done = useRef(onDone);

  useEffect(() => {
    done.current = onDone;
  }, [onDone]);

  const play = useCallback(() => {
    const el = audio.current;
    if (!el) return;
    setStatus("loading");
    el.play().catch(() => {
      setStatus("idle");
      done.current?.();
    });
  }, []);

  useEffect(() => {
    if (autoPlay && audio.current?.paused) play();
  }, [autoPlay, play]);

  const toggle = () => (audio.current?.paused ? play() : audio.current?.pause());
  const known = Number.isFinite(duration) && duration > 0;

  return (
    <div className="flex min-w-48 items-center gap-2">
      <button
        type="button"
        onClick={toggle}
        aria-label={status === "playing" ? `Pause: ${label}` : `Play: ${label}`}
        className="grid size-10 shrink-0 place-items-center rounded-full bg-brand text-white transition hover:bg-brand-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
      >
        {status === "loading" ? (
          <Loader2 className="size-5 animate-spin" aria-hidden />
        ) : status === "playing" ? (
          <Pause className="size-5" aria-hidden />
        ) : (
          <Play className="size-5 translate-x-px" aria-hidden />
        )}
      </button>
      <div className="flex-1">
        <div className="h-1.5 overflow-hidden rounded-full bg-ink/12">
          <div className="h-full bg-brand transition-[width]" style={{ width: `${known ? (position / duration) * 100 : 0}%` }} />
        </div>
        <div className="mt-1 text-[11px] tabular-nums text-ink-muted" aria-live="off">
          {status === "error" ? "Audio unavailable" : known ? seconds(status === "idle" && !position ? duration : position) : "\u00a0"}
        </div>
      </div>
      <audio
        ref={audio}
        src={src}
        preload="none"
        onPlaying={() => setStatus("playing")}
        onPause={() => setStatus("idle")}
        onTimeUpdate={(e) => setPosition(e.currentTarget.currentTime)}
        onLoadedMetadata={(e) => setDuration(e.currentTarget.duration)}
        onEnded={() => {
          setPosition(0);
          done.current?.();
        }}
        onError={() => {
          setStatus("error");
          done.current?.();
        }}
      />
    </div>
  );
}
