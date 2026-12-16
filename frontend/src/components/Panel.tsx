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
    <section lang="en" className="print-root flex h-full flex-col overflow-hidden bg-stone-50" aria-label="Records built from the conversation">
      <header className="no-print flex items-center gap-2 border-b border-stone-200 bg-white px-4 py-2.5">
        <div className="min-w-0 flex-1">
          <h2 className="text-sm font-semibold">Built from her voice</h2>
          <p className="truncate text-xs text-stone-500">Everything here was created by talking. Nothing was typed into a form.</p>
        </div>
        <button type="button" onClick={onClose} aria-label="Close panel" className="grid size-9 place-items-center rounded-full hover:bg-stone-100 lg:hidden">
          <X className="size-5" aria-hidden />
        </button>
      </header>

      <div className="no-print flex border-b border-stone-200 bg-white px-2" role="tablist" aria-label="Records">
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
              tab === t.id ? "border-brand font-semibold text-brand" : "border-transparent text-stone-600 hover:text-stone-900"
            }`}
          >
            {t.icon}
            <span>{t.label}</span>
            <span className="hidden text-xs text-stone-500 sm:inline" lang="te">
              {t.te}
            </span>
          </button>
        ))}
      </div>

      <div id="panel-body" role="tabpanel" aria-labelledby={`tab-${tab}`} className="print-root flex-1 overflow-y-auto p-4">
        {tab === "passport" ? (
          <PassportView uid={uid} revision={revision} />
        ) : !overview ? (
          <p className="text-sm text-stone-500">Loading…</p>
        ) : tab === "ledger" ? (
          <LedgerTab overview={overview} onDelete={onDeleteEntry} />
        ) : tab === "insights" ? (
          <InsightsTab overview={overview} />
        ) : (
          <TrustTab overview={overview} health={health} busy={busy} onLoadDemo={onLoadDemo} onDeleteAll={onDeleteAll} />
        )}
      </div>
    </section>
  );
}
