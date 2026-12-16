import { inr } from "../lib/format";
import type { Overview } from "../types";
import { Empty, Metric, Section, TD, TH } from "./ui";

const OVERDUE_DAYS = 14;

/** What her own numbers say: monthly picture, profit on each product, and who owes her. */
export function InsightsTab({ overview }: { overview: Overview }) {
  const { stats, products, receivables } = overview;
  if (!stats.entries) return <Empty>Insights appear once there are some records.</Empty>;
  const due = receivables.reduce((sum, r) => sum + r.amount, 0);

  return (
    <>
      <Section
        title="Monthly picture"
        hint={
          stats.enough_history
            ? `30-day averages over ${stats.span_days} days of records.`
            : `Only ${stats.span_days} days of records so far, so treat these 30-day averages as rough.`
        }
      >
        <div className="grid grid-cols-3 gap-2">
          <Metric label="Income" value={inr(stats.monthly_income)} />
          <Metric label="Expenses" value={inr(stats.monthly_expense)} />
          <Metric label="Left over" value={inr(stats.monthly_surplus)} tone={stats.monthly_surplus < 0 ? "text-rose-700" : "text-emerald-700"} />
        </div>
      </Section>

      <Section title="Profit on each product" hint="Selling price minus the making cost she described. Arithmetic is done in code, not by the AI.">
        {products.length === 0 ? (
          <Empty>No products recorded yet.</Empty>
        ) : (
          <div className="overflow-x-auto rounded-lg border border-stone-200 bg-white">
            <table className="w-full text-sm">
              <thead className="border-b border-stone-200 bg-stone-50">
                <tr>
                  <th className={TH}>Product</th>
                  <th className={`${TH} text-right`}>Price</th>
                  <th className={`${TH} text-right`}>Making cost</th>
                  <th className={`${TH} text-right`}>Per unit</th>
                  <th className={`${TH} text-right`}>Sold</th>
                </tr>
              </thead>
              <tbody>
                {products.map((p) => (
                  <tr key={p.name} className="border-b border-stone-100 last:border-0">
                    <td className={TD}>
                      <span lang="te">{p.name}</span>
                      {p.suggested_price != null && (
                        <span className="block text-xs font-medium text-rose-700">
                          Raise to {inr(p.suggested_price)} (+{inr(p.raise_by)})
                        </span>
                      )}
                      {p.components.length > 0 && (
                        <span className="block text-xs text-stone-500" lang="te">
                          {p.components.map((c) => `${c.name} ${inr(c.cost)}`).join(" + ")}
                        </span>
                      )}
                    </td>
                    <td className={`${TD} text-right tabular-nums`}>{inr(p.price)}</td>
                    <td className={`${TD} text-right tabular-nums`}>{p.unit_cost == null ? <span className="text-xs text-stone-500">not told yet</span> : inr(p.unit_cost)}</td>
                    <td className={`${TD} text-right font-semibold tabular-nums ${p.margin != null && p.margin < 0 ? "text-rose-700" : "text-emerald-700"}`}>
                      {p.margin == null ? "—" : inr(p.margin)}
                    </td>
                    <td className={`${TD} text-right tabular-nums`}>{p.units_sold}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Section>

      <Section title="Money owed to her (baaki)" hint={due ? `${inr(due)} in total. Dues older than ${OVERDUE_DAYS} days are highlighted.` : undefined}>
        {receivables.length === 0 ? (
          <Empty>Nobody owes her money right now.</Empty>
        ) : (
          <ul className="divide-y divide-stone-100 rounded-lg border border-stone-200 bg-white text-sm">
            {receivables.map((r) => (
              <li key={r.name} className="flex items-center justify-between px-3 py-2">
                <span lang="te">{r.name === "?" ? "Name not given" : r.name}</span>
                <span className="flex items-center gap-3">
                  <span className={`text-xs ${r.days >= OVERDUE_DAYS ? "font-semibold text-rose-700" : "text-stone-500"}`}>{r.days} days</span>
                  <span className="font-semibold tabular-nums">{inr(r.amount)}</span>
                </span>
              </li>
            ))}
          </ul>
        )}
      </Section>
    </>
  );
}
