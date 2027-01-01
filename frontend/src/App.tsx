import { RefreshCw, WifiOff } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { Chat } from "./components/Chat";
import { Panel, type Tab } from "./components/Panel";
import type { Recording } from "./hooks/useRecorder";
import { api, ApiError, type Outgoing } from "./lib/api";
import type { Button, Health, Message, Overview } from "./types";

const USER_KEY = "nammakam_user_v1";
const CONNECTION_ERROR = "కనెక్షన్ సమస్య వచ్చింది. మళ్ళీ ప్రయత్నించండి.";

type Preview = Pick<Message, "kind"> & { text?: string; media_url?: string };

const TABS: Tab[] = ["ledger", "insights", "passport", "trust"];
/** The panel tab can be chosen by the address, e.g. /#passport, so a helper can be sent straight to it. */
const tabFromAddress = (): Tab => TABS.find((t) => t === window.location.hash.slice(1)) ?? "ledger";

const pauseAllAudio = () => document.querySelectorAll("audio").forEach((a) => a.pause());

/** Resume the saved conversation, or start a new one if there is none (or the server no longer knows it). */
async function openConversation(): Promise<{ uid: string; messages: Message[] }> {
  const saved = localStorage.getItem(USER_KEY);
  if (saved) {
    try {
      return { uid: saved, messages: await api.messages(saved) };
    } catch (e) {
      if (!(e instanceof ApiError && e.status === 404)) throw e;
    }
  }
  const created = await api.createUser();
  localStorage.setItem(USER_KEY, created.user_id);
  return { uid: created.user_id, messages: created.messages };
}

export default function App() {
  const [uid, setUid] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [overview, setOverview] = useState<Overview | null>(null);
  const [health, setHealth] = useState<Health | null>(null);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [playQueue, setPlayQueue] = useState<string[]>([]);
  const [tab, setTab] = useState<Tab>(tabFromAddress);
  const [panelOpen, setPanelOpen] = useState(false);
  const [revision, setRevision] = useState(0);
  const started = useRef(false);

  const refresh = useCallback(async (id: string) => {
    try {
      setOverview(await api.overview(id));
      setRevision((r) => r + 1);
    } catch {
      setError(CONNECTION_ERROR);
    }
  }, []);

  const connect = useCallback(() => {
    setError(null);
    openConversation()
      .then(({ uid: id, messages: history }) => {
        setUid(id);
        setMessages(history);
        void refresh(id);
      })
      .catch(() => setError(CONNECTION_ERROR));
    api.health().then(setHealth, () => undefined);
  }, [refresh]);

  useEffect(() => {
    if (started.current) return; // React StrictMode runs effects twice in development
    started.current = true;
    connect();
  }, [connect]);

  const send = useCallback(
    async (out: Outgoing, preview: Preview) => {
      if (!uid || sending) return;
      pauseAllAudio();
      setPlayQueue([]);
      setError(null);
      setSending(true);
      const temp: Message = {
        id: `temp-${Date.now()}`,
        role: "user",
        kind: preview.kind,
        text: preview.text ?? null,
        media_url: preview.media_url,
        created_at: new Date().toISOString(),
        buttons: [],
        cards: [],
        persona: null,
      };
      setMessages((m) => [...m, temp]);
      try {
        const result = await api.send(uid, out);
        if (result.reset) setMessages(await api.messages(uid));
        else setMessages((m) => [...m.filter((x) => x.id !== temp.id), result.user_message, ...result.bot_messages]);
        setPlayQueue(result.bot_messages.map((b) => b.id));
        void refresh(uid);
      } catch {
        setMessages((m) => m.filter((x) => x.id !== temp.id));
        setError(CONNECTION_ERROR);
      } finally {
        if (preview.media_url) URL.revokeObjectURL(preview.media_url);
        setSending(false);
      }
    },
    [uid, sending, refresh],
  );

  const onText = (text: string) => void send({ text }, { kind: "text", text });
  const onButton = (b: Button) => void send({ text: b.label, action: b.action }, { kind: "text", text: b.label });
  const onVoice = useCallback(
    (r: Recording) => void send({ file: r.blob, filename: r.filename }, { kind: "audio", media_url: URL.createObjectURL(r.blob) }),
    [send],
  );
  const onPhoto = (file: File) => void send({ file, filename: file.name }, { kind: "image", media_url: URL.createObjectURL(file) });
  const onAudioDone = useCallback((id: string) => setPlayQueue((q) => (q[0] === id ? q.slice(1) : q)), []);
  const onRecordStart = () => {
    pauseAllAudio();
    setPlayQueue([]);
  };
  const openPassport = () => {
    setTab("passport");
    setPanelOpen(true);
  };

  /** Panel actions that change her data: run, then reload what the panel shows. */
  const change = async (action: (id: string) => Promise<void>) => {
    if (!uid) return;
    setSending(true);
    try {
      await action(uid);
      await refresh(uid);
    } catch {
      setError(CONNECTION_ERROR);
    } finally {
      setSending(false);
    }
  };
  const onDeleteEntry = (txn: string) => void change(async (id) => void (await api.deleteTransaction(id, txn)));
  const onLoadDemo = () =>
    void change(async (id) => {
      const note = await api.loadDemo(id);
      setMessages((m) => [...m, note]);
      setTab("ledger");
    });
  const onDeleteAll = () => {
    if (!window.confirm("Delete all messages, voice notes, photos, records and profile? This cannot be undone.")) return;
    void change(async (id) => setMessages((await api.deleteData(id)).messages));
  };

  return (
    <div className="mx-auto flex h-full max-w-[1520px] gap-4 lg:p-4 print:block print:h-auto print:p-0">
      <div className="no-print h-full w-full shrink-0 overflow-hidden lg:w-[416px] lg:rounded-2xl lg:ring-1 lg:ring-black/10 lg:shadow-[0_12px_32px_-16px_rgba(27,42,65,0.28)]">
        <Chat
          messages={messages}
          sending={sending}
          error={error}
          playQueue={playQueue}
          onAudioDone={onAudioDone}
          onText={onText}
          onButton={onButton}
          onVoice={onVoice}
          onPhoto={onPhoto}
          onRecordStart={onRecordStart}
          onOpenPassport={openPassport}
          onOpenPanel={() => setPanelOpen(true)}
        />
      </div>
      {/* Paper is narrower than the lg breakpoint, so the panel must be shown for print explicitly. */}
      <div className={`print-root min-w-0 flex-1 overflow-hidden lg:static lg:block lg:rounded-lg lg:border lg:border-rule lg:bg-paper print:block ${panelOpen ? "fixed inset-0 z-10" : "hidden"}`}>
        {uid ? (
          <Panel
            uid={uid}
            tab={tab}
            onTab={setTab}
            overview={overview}
            health={health}
            revision={revision}
            busy={sending}
            onClose={() => setPanelOpen(false)}
            onDeleteEntry={onDeleteEntry}
            onLoadDemo={onLoadDemo}
            onDeleteAll={onDeleteAll}
          />
        ) : error ? (
          <div className="flex h-full flex-col items-center justify-center bg-paper p-6 text-center">
            <WifiOff className="mb-3 size-8 text-kumkuma" aria-hidden />
            <h2 className="text-base font-semibold tracking-[-0.01em] text-ink">Cannot reach the Nammakam server</h2>
            <p className="mt-1.5 max-w-sm text-sm leading-relaxed text-ink-muted">
              Make sure the FastAPI backend is running on port 8787 and not blocked by another app, then try again.
            </p>
            <button
              type="button"
              onClick={connect}
              className="mt-4 inline-flex items-center gap-1.5 rounded-md bg-brand px-4 py-2 text-sm font-medium text-white hover:bg-brand-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
            >
              <RefreshCw className="size-4" aria-hidden />
              Retry connection
            </button>
          </div>
        ) : (
          <div className="flex h-full items-center justify-center bg-paper text-sm text-ink-muted">Connecting to Nammakam…</div>
        )}
      </div>
    </div>
  );
}
