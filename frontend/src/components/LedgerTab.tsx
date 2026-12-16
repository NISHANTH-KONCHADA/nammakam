import { Camera, Keyboard, Mic, Sparkles, Trash2 } from "lucide-react";
import { inr, shortDate } from "../lib/format";
import type { Overview, Transaction } from "../types";
import { Empty, Metric, Section, TD, TH } from "./ui";

const KIND: Record<Transaction["kind"], { label: string; tone: string }> = {
  sale: { label: "Sale", tone: "bg-emerald-100 text-emerald-900" },
  expense: { label: "Expense", tone: "bg-rose-100 text-rose-900" },
  credit_given: { label: "Due (baaki)", tone: "bg-amber-100 text-amber-900" },
  payment_received: { label: "Dues received", tone: "bg-sky-100 text-sky-900" },
  asset_purchase: { label: "Equipment", tone: "bg-violet-100 text-violet-900" },
};
const SOURCE = {
  voice: { label: "Voice note", Icon: Mic },
  photo: { label: "Photo", Icon: Camera },
  text: { label: "Typed", Icon: Keyboard },
  demo: { label: "Sample data", Icon: Sparkles },
};

type Props = { overview: Overview; onDelete: (id: string) => void };

/** The account book that wrote itself, with where each entry came from. */
export function LedgerTab({ overview, onDelete }: Props) {
  const { today, stats, weeks, transactions } = overview;
  if (!stats.entries)
    return (
      <Empty>
        No records yet. Send a voice note such as “ఈ రోజు 5 బ్లౌజులు అమ్మాను, ఒక్కొక్కటి 150”, or load the sample data from the
        Trust tab.
      </Empty>
    );
  const peak = Math.max(1, ...weeks.map((w) => Math.max(w.income, w.expense)));

  return (
    <>
      <Section title="Today">
        <div className="grid grid-cols-3 gap-2">
          <Metric label="Sales" value={inr(today.income)} />
          <Metric label="Expenses" value={inr(today.expense)} />
          <Metric label="Left over" value={inr(today.surplus)} tone={today.surplus < 0 ? "text-rose-700" : "text-emerald-700"} />
        </div>
      </Section>

      <Section
        title="Record strength"
        hint={`${stats.days_logged} days with entries over ${stats.span_days} days · ${stats.entries} entries · ${stats.confirmed_pct}% confirmed by the owner`}
      >
        <div className="flex flex-wrap gap-1.5">
          {Object.entries(stats.sources).map(([source, count]) => {
            const { label, Icon } = SOURCE[source as keyof typeof SOURCE] ?? SOURCE.text;
            return (
              <span key={source} className="inline-flex items-center gap-1 rounded-full bg-stone-200 px-2.5 py-1 text-xs">
                <Icon className="size-3.5" aria-hidden />
                {label}: {count}
              </span>
            );
          })}
        </div>
      </Section>

      <Section title="Week by week" hint="Sales (green) and expenses (red) for each seven-day period since the first record.">
        <ul className="space-y-1.5">
          {weeks.map((w) => (
            <li key={w.start} className="grid grid-cols-[4.5rem_1fr_5rem] items-center gap-2 text-xs">
              <span className="text-stone-500">
                {shortDate(w.start)}
                {!w.full && " …"}
              </span>
              <span className="space-y-0.5">
                <span className="block h-2 rounded-sm bg-emerald-500" style={{ width: `${(w.income / peak) * 100}%` }} />
                <span className="block h-2 rounded-sm bg-rose-400" style={{ width: `${(w.expense / peak) * 100}%` }} />
              </span>
              <span className={`text-right font-medium tabular-nums ${w.surplus < 0 ? "text-rose-700" : ""}`}>{inr(w.surplus)}</span>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Entries" hint="Newest first. The quoted words are what she said when the entry was made.">
        <div className="overflow-x-auto rounded-lg border border-stone-200 bg-white">
          <table className="w-full text-sm">
            <thead className="border-b border-stone-200 bg-stone-50">
              <tr>
                <th className={TH}>Date</th>
                <th className={TH}>Entry</th>
                <th className={`${TH} text-right`}>Amount</th>
                <th className={TH}>
                  <span className="sr-only">Source and actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {transactions.map((t) => {
                const { label, Icon } = SOURCE[t.source];
                return (
                  <tr key={t.id} className="border-b border-stone-100 last:border-0">
                    <td className={`${TD} whitespace-nowrap text-xs text-stone-500`}>{shortDate(t.txn_date)}</td>
                    <td className={TD}>
                      <span className={`mr-1.5 rounded px-1.5 py-0.5 text-[11px] font-medium ${KIND[t.kind].tone}`}>{KIND[t.kind].label}</span>
                      <span lang="te">
                        {[t.item, t.quantity ? `× ${t.quantity}` : null, t.counterparty].filter(Boolean).join(" ")}
                      </span>
                      {t.status === "pending" && <span className="ml-1.5 text-[11px] text-amber-700">not yet confirmed</span>}
                      {t.evidence && (
                        <span className="block text-xs italic text-stone-500" lang="te">
                          “{t.evidence}”
                        </span>
                      )}
                    </td>
                    <td className={`${TD} text-right font-medium tabular-nums`}>{inr(t.amount)}</td>
                    <td className={`${TD} whitespace-nowrap text-right`}>
                      <Icon className="mr-1 inline size-3.5 text-stone-500" aria-label={label} />
                      <button
                        type="button"
                        onClick={() => onDelete(t.id)}
                        aria-label={`Delete entry of ${inr(t.amount)} on ${shortDate(t.txn_date)}`}
                        className="rounded p-1 text-stone-500 hover:bg-rose-50 hover:text-rose-700 focus-visible:outline-2 focus-visible:outline-brand"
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
