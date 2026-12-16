import { useCallback, useEffect, useRef, useState } from "react";

// The speech-to-text API accepts clips under 30 seconds, so recording stops just before that.
const MAX_SECONDS = 28;
const PREFERRED = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg"];

export type Recording = { blob: Blob; filename: string };

/** Records one voice note from the microphone. `onDone` receives it unless recording was cancelled. */
export function useRecorder(onDone: (recording: Recording) => void) {
  const [recording, setRecording] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [denied, setDenied] = useState(false);
  const recorder = useRef<MediaRecorder | null>(null);
  const cancelled = useRef(false);
  const timer = useRef<number | undefined>(undefined);
  const done = useRef(onDone);

  useEffect(() => {
    done.current = onDone;
  }, [onDone]);

  const stop = useCallback((cancel = false) => {
    cancelled.current = cancel;
    if (recorder.current?.state === "recording") recorder.current.stop();
  }, []);

  const start = useCallback(async () => {
    setDenied(false);
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      setDenied(true);
      return;
    }
    const mimeType = PREFERRED.find((m) => MediaRecorder.isTypeSupported(m));
    const rec = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
    const chunks: Blob[] = [];
    rec.ondataavailable = (e) => {
      if (e.data.size) chunks.push(e.data);
    };
    rec.onstop = () => {
      stream.getTracks().forEach((track) => track.stop());
      window.clearInterval(timer.current);
      setRecording(false);
      if (cancelled.current || !chunks.length) return;
      const type = (rec.mimeType || "audio/webm").split(";")[0];
      done.current({ blob: new Blob(chunks, { type }), filename: `note.${type.split("/")[1]}` });
    };
    recorder.current = rec;
    cancelled.current = false;
    rec.start();
    setElapsed(0);
    setRecording(true);
    const began = Date.now();
    timer.current = window.setInterval(() => {
      const s = (Date.now() - began) / 1000;
      setElapsed(s);
      if (s >= MAX_SECONDS && rec.state === "recording") rec.stop();
    }, 200);
  }, []);

  useEffect(
    () => () => {
      cancelled.current = true;
      window.clearInterval(timer.current);
      if (recorder.current?.state === "recording") recorder.current.stop();
    },
    [],
  );

  return { recording, elapsed, denied, start, stop, maxSeconds: MAX_SECONDS };
}
