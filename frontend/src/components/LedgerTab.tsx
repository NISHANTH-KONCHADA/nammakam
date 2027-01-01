import { Camera, Database, Keyboard, Mic, Sparkles, Trash2 } from "lucide-react";
import { inr, shortDate } from "../lib/format";
import type { Overview, Transaction } from "../types";
import { Empty, Metric, Section, TD, TH } from "./ui";

const KIND: Record<Transaction["kind"], { label: string; tone: string }> = {
  sale: { label: "Sale", tone: "bg-bubble-me text-brand" },
  expense: { label: "Expense", tone: "bg-[#fbeee9] text-kumkuma" },
  credit_given: { label: "Due (baaki)", tone: "bg-haldi-wash text-haldi" },
  payment_received: { label: "Dues received", tone: "bg-[#e7eef5] text-ink" },
  asset_purchase: { label: "Equipment", tone: "bg-paper-alt text-ink" },
};
const SOURCE = {
  voice: { label: "Voice note", Icon: Mic },
  photo: { label: "Photo", Icon: Camera },
  text: { label: "Typed", Icon: Keyboard },
  demo: { label: "Sample data", Icon: Sparkles },
};

type Props = { overview: Overview; busy: boolean; onLoadDemo: () => void; onDelete: (id: string) => void };

/** The account book that wrote itself, with where each entry came from. */
export function LedgerTab({ overview, busy, onLoadDemo, onDelete }: Props) {
  const { today, stats, weeks, transactions } = overview;
  if (!stats.entries)
    return (
      <div className="space-y-3">
        <Empty>
          No records yet. Send a voice note such as “ఈ రోజు 5 బ్లౌజులు అమ్మాను, ఒక్కొక్కటి 150”, or load sample data below to explore the ledger.
        </Empty>
        <div>
          <button
            type="button"
            disabled={busy}
            onClick={onLoadDemo}
            className="inline-flex items-center gap-1.5 rounded-md border border-ink/25 bg-white px-3.5 py-2 text-sm font-medium text-ink hover:bg-paper-alt disabled:opacity-50"
          >
            <Database className="size-4" aria-hidden />
            Load sample data (Lakshmi, 6 weeks)
          </button>
        </div>
      </div>
    );
  const peak = Math.max(1, ...weeks.map((w) => Math.max(w.income, w.expense)));

  return (
    <>
      <Section title="Today">
        <div className="grid grid-cols-3 gap-4 py-1">
          <Metric label="Sales" value={inr(today.income)} />
          <Metric label="Expenses" value={inr(today.expense)} tone="text-kumkuma" />
          <Metric label="Left over" value={inr(today.surplus)} tone={today.surplus < 0 ? "text-kumkuma" : "text-brand"} />
        </div>
      </Section>

      <Section
        title="Record strength"
        hint={`${stats.days_logged} days logged over ${stats.span_days} days, ${stats.entries} entries, ${stats.confirmed_pct}% confirmed by the owner.`}
      >
        <div className="flex flex-wrap gap-2">
          {Object.entries(stats.sources).map(([source, count]) => {
            const { label, Icon } = SOURCE[source as keyof typeof SOURCE] ?? SOURCE.text;
            return (
              <span key={source} className="inline-flex items-center gap-1.5 rounded-md border border-rule bg-paper-alt px-2.5 py-1 text-xs text-ink">
                <Icon className="size-3.5 text-ink-muted" aria-hidden />
                {label}: {count}
              </span>
            );
          })}
        </div>
      </Section>

      <Section title="Week by week" hint="Sales (green) and expenses (red ink) for each seven-day period since the first record.">
        <ul className="divide-y divide-rule/70">
          {weeks.map((w) => (
            <li key={w.start} className="grid grid-cols-[4.75rem_1fr_5.5rem] items-center gap-3 py-2 text-xs">
              <span className="tabular-nums text-ink-muted">
                {shortDate(w.start)}
                {!w.full && " (part)"}
              </span>
              <span className="space-y-1">
                <span className="block h-2 rounded-[2px] bg-brand" style={{ width: `${(w.income / peak) * 100}%` }} />
                <span className="block h-2 rounded-[2px] bg-kumkuma/80" style={{ width: `${(w.expense / peak) * 100}%` }} />
              </span>
              <span className={`text-right font-semibold tabular-nums ${w.surplus < 0 ? "text-kumkuma" : "text-ink"}`}>{inr(w.surplus)}</span>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Entries" hint="Newest first. The quoted words are what she said when the entry was recorded.">
        <div className="overflow-x-auto border-y border-rule bg-white">
          <table className="w-full text-sm">
            <thead className="border-b border-rule bg-paper-alt">
              <tr>
                <th className={TH}>Date</th>
                <th className={TH}>Entry</th>
                <th className={`${TH} text-right`}>Amount</th>
                <th className={TH}>
                  <span className="sr-only">Source and actions</span>
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-rule/70">
              {transactions.map((t) => {
                const { label, Icon } = SOURCE[t.source];
                return (
                  <tr key={t.id} className="hover:bg-paper/60">
                    <td className={`${TD} whitespace-nowrap text-xs tabular-nums text-ink-muted`}>{shortDate(t.txn_date)}</td>
                    <td className={TD}>
                      <span className={`mr-1.5 inline-block rounded px-1.5 py-0.5 text-[11px] font-medium ${KIND[t.kind].tone}`}>{KIND[t.kind].label}</span>
                      <span lang="te" className="text-ink">
                        {[t.item, t.quantity ? `× ${t.quantity}` : null, t.counterparty].filter(Boolean).join(" ")}
                      </span>
                      {t.status === "pending" && <span className="ml-1.5 text-[11px] font-medium text-haldi">unconfirmed</span>}
                      {t.evidence && (
                        <span className="mt-0.5 block text-xs italic text-ink-muted" lang="te">
                          “{t.evidence}”
                        </span>
                      )}
                    </td>
                    <td className={`${TD} text-right font-semibold tabular-nums text-ink`}>{inr(t.amount)}</td>
                    <td className={`${TD} whitespace-nowrap text-right`}>
                      <Icon className="mr-1.5 inline size-3.5 text-ink-muted" aria-label={label} />
                      <button
                        type="button"
                        onClick={() => onDelete(t.id)}
                        aria-label={`Delete entry of ${inr(t.amount)} on ${shortDate(t.txn_date)}`}
                        className="rounded p-1 text-ink-muted hover:bg-[#fbeee9] hover:text-kumkuma focus-visible:outline-2 focus-visible:outline-brand"
                      >
                        <Trash2 className="size-3.5" aria-hidden />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Section>
    </>
  );
}
