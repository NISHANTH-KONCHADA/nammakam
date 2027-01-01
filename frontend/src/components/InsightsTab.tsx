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
        <div className="grid grid-cols-3 gap-4 py-1">
          <Metric label="Income" value={inr(stats.monthly_income)} />
          <Metric label="Expenses" value={inr(stats.monthly_expense)} tone="text-kumkuma" />
          <Metric label="Left over" value={inr(stats.monthly_surplus)} tone={stats.monthly_surplus < 0 ? "text-kumkuma" : "text-brand"} />
        </div>
      </Section>

      <Section title="Profit on each product" hint="Selling price minus the making cost she described. Arithmetic runs in code, not in the model.">
        {products.length === 0 ? (
          <Empty>No products recorded yet.</Empty>
        ) : (
          <div className="overflow-x-auto border-y border-rule bg-white">
            <table className="w-full text-sm">
              <thead className="border-b border-rule bg-paper-alt">
                <tr>
                  <th className={TH}>Product</th>
                  <th className={`${TH} text-right`}>Price</th>
                  <th className={`${TH} text-right`}>Making cost</th>
                  <th className={`${TH} text-right`}>Per unit</th>
                  <th className={`${TH} text-right`}>Sold</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-rule/70">
                {products.map((p) => (
                  <tr key={p.name}>
                    <td className={TD}>
                      <span lang="te" className="font-medium text-ink">{p.name}</span>
                      {p.suggested_price != null && (
                        <span className="mt-0.5 block text-xs font-medium text-kumkuma">
                          Raise to {inr(p.suggested_price)} (+{inr(p.raise_by)})
                        </span>
                      )}
                      {p.components.length > 0 && (
                        <span className="mt-0.5 block text-xs text-ink-muted" lang="te">
                          {p.components.map((c) => `${c.name} ${inr(c.cost)}`).join(" + ")}
                        </span>
                      )}
                    </td>
                    <td className={`${TD} text-right tabular-nums`}>{inr(p.price)}</td>
                    <td className={`${TD} text-right tabular-nums`}>{p.unit_cost == null ? <span className="text-xs text-ink-muted">not told yet</span> : inr(p.unit_cost)}</td>
                    <td className={`${TD} text-right font-semibold tabular-nums ${p.margin != null && p.margin < 0 ? "text-kumkuma" : "text-brand"}`}>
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

      <Section title="Money owed to her (baaki)" hint={due ? `${inr(due)} in total. Dues older than ${OVERDUE_DAYS} days are highlighted in red ink.` : undefined}>
        {receivables.length === 0 ? (
          <Empty>Nobody owes her money right now.</Empty>
        ) : (
          <ul className="divide-y divide-rule/70 border-y border-rule bg-white text-sm">
            {receivables.map((r) => (
              <li key={r.name} className="flex items-center justify-between px-3 py-2.5">
                <span lang="te" className="font-medium text-ink">{r.name === "?" ? "Name not given" : r.name}</span>
                <span className="flex items-center gap-4">
                  <span className={`text-xs tabular-nums ${r.days >= OVERDUE_DAYS ? "font-semibold text-kumkuma" : "text-ink-muted"}`}>{r.days} days</span>
                  <span className="font-semibold tabular-nums text-ink">{inr(r.amount)}</span>
                </span>
              </li>
            ))}
          </ul>
        )}
      </Section>
    </>
  );
}
