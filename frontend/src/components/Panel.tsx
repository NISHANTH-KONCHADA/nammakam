import { BookOpenText, FileText, ShieldCheck, TrendingUp, X } from "lucide-react";
import type { ReactNode } from "react";
import type { Health, Overview } from "../types";
import { InsightsTab } from "./InsightsTab";
import { LedgerTab } from "./LedgerTab";
import { PassportView } from "./PassportView";
import { TrustTab } from "./TrustTab";

export type Tab = "ledger" | "insights" | "passport" | "trust";

const TABS: { id: Tab; label: string; te: string; icon: ReactNode }[] = [
  { id: "ledger", label: "Ledger", te: "పద్దు", icon: <BookOpenText className="size-4" aria-hidden /> },
  { id: "insights", label: "Insights", te: "తెలుసుకో", icon: <TrendingUp className="size-4" aria-hidden /> },
  { id: "passport", label: "Passport", te: "పాస్‌పోర్ట్", icon: <FileText className="size-4" aria-hidden /> },
  { id: "trust", label: "Trust", te: "నమ్మకం", icon: <ShieldCheck className="size-4" aria-hidden /> },
];

type Props = {
  uid: string;
  tab: Tab;
  onTab: (tab: Tab) => void;
  overview: Overview | null;
  health: Health | null;
  /** Bumped whenever the ledger changes, so the Passport reloads. */
  revision: number;
  busy: boolean;
  onClose: () => void;
  onDeleteEntry: (id: string) => void;
  onLoadDemo: () => void;
  onDeleteAll: () => void;
};

/** What Nammakam has built from her words: for the helper, the banker and the judges. */
export function Panel({ uid, tab, onTab, overview, health, revision, busy, onClose, onDeleteEntry, onLoadDemo, onDeleteAll }: Props) {
  return (
    <section lang="en" className="print-root flex h-full flex-col overflow-hidden bg-paper" aria-label="Records built from the conversation">
      <header className="no-print flex items-center gap-3 border-b border-rule bg-paper-alt px-5 py-3">
        <div className="min-w-0 flex-1">
          <h2 className="text-[15px] font-semibold tracking-[-0.015em] text-ink">Account book</h2>
          <p className="truncate text-xs text-ink-muted">Every figure here comes straight from her voice notes, checked in code.</p>
        </div>
        <button type="button" onClick={onClose} aria-label="Close panel" className="grid size-9 place-items-center rounded-md text-ink hover:bg-black/5 lg:hidden">
          <X className="size-5" aria-hidden />
        </button>
      </header>

      <div className="no-print flex border-b border-rule bg-paper px-3" role="tablist" aria-label="Records">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            id={`tab-${t.id}`}
            aria-selected={tab === t.id}
            aria-controls="panel-body"
            onClick={() => onTab(t.id)}
            className={`flex items-center gap-1.5 border-b-2 px-3 py-2.5 text-sm transition focus-visible:outline-2 focus-visible:outline-brand ${
              tab === t.id ? "border-ink font-semibold text-ink" : "border-transparent text-ink-muted hover:text-ink"
            }`}
          >
            {t.icon}
            <span>{t.label}</span>
            <span className="hidden text-xs text-ink-muted sm:inline" lang="te">
              {t.te}
            </span>
          </button>
        ))}
      </div>

      <div id="panel-body" role="tabpanel" aria-labelledby={`tab-${tab}`} className="print-root flex-1 overflow-y-auto px-5 py-5">
        {tab === "passport" ? (
          <PassportView uid={uid} revision={revision} busy={busy} onLoadDemo={onLoadDemo} />
        ) : !overview ? (
          <p className="text-sm text-ink-muted">Loading records…</p>
        ) : tab === "ledger" ? (
          <LedgerTab overview={overview} busy={busy} onLoadDemo={onLoadDemo} onDelete={onDeleteEntry} />
        ) : tab === "insights" ? (
          <InsightsTab overview={overview} />
        ) : (
          <TrustTab overview={overview} health={health} busy={busy} onLoadDemo={onLoadDemo} onDeleteAll={onDeleteAll} />
        )}
      </div>
    </section>
  );
}
