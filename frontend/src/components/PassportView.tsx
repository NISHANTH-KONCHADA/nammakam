import { Database, ExternalLink, Printer } from "lucide-react";
import { type ReactNode, useEffect, useState } from "react";
import { api } from "../lib/api";
import { inr, shortDate } from "../lib/format";
import type { Passport, Scheme, SchemeStatus } from "../types";
import { StatusIcon } from "./Cards";
import { Empty, Section, TD, TH } from "./ui";

const STATUS: Record<SchemeStatus, string> = {
  eligible: "Appears to fit",
  check: "Needs checking",
  not_eligible: "Does not fit",
  done: "Already done",
};

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-xs text-ink-muted">{label}</dt>
      <dd className="mt-0.5 text-sm font-medium tabular-nums text-ink">{children == null || children === "" ? "—" : children}</dd>
    </div>
  );
}

function SchemeBlock({ scheme }: { scheme: Scheme }) {
  return (
    <li className="break-inside-avoid border-b border-rule py-3 last:border-b-0">
      <div className="flex items-start gap-2.5">
        <StatusIcon status={scheme.status} />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-ink">
            {scheme.name} <span className="font-normal text-ink-muted" lang="te">({scheme.name_te})</span>
          </p>
          <p className="text-xs font-medium text-ink-muted">
            {STATUS[scheme.status]} · {scheme.headline}
          </p>
        </div>
      </div>
      <ul className="mt-2 list-disc space-y-0.5 pl-10 text-sm text-ink/90">
        {scheme.reasons.map((r) => (
          <li key={r}>{r}</li>
        ))}
      </ul>
      {scheme.to_confirm.length > 0 && (
        <div className="mt-2 pl-6 text-sm">
          <p className="text-xs font-medium text-ink-muted">To confirm at the bank or centre</p>
          <ul className="mt-0.5 list-disc space-y-0.5 pl-5 text-ink/90">
            {scheme.to_confirm.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
        </div>
      )}
      {scheme.next_step && <p className="mt-2 pl-6 text-sm text-haldi">{scheme.next_step}</p>}
      {scheme.status !== "not_eligible" && <p className="mt-2 pl-6 text-sm text-ink-muted">How to apply: {scheme.apply}</p>}
      <p className="mt-2 pl-6 text-xs text-ink-muted">
        Source:{" "}
        <a href={scheme.source.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-0.5 font-medium text-brand underline underline-offset-2">
          {scheme.source.title}
          <ExternalLink className="size-3" aria-hidden />
        </a>{" "}
        (checked {shortDate(scheme.verified_on)})
      </p>
    </li>
  );
}

/** The bank-facing document. Printing the page prints only this. */
export function PassportView({
  uid,
  revision,
  busy = false,
  onLoadDemo,
}: {
  uid: string;
  revision: number;
  busy?: boolean;
  onLoadDemo?: () => void;
}) {
  const [doc, setDoc] = useState<Passport | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let live = true;
    api
      .passport(uid)
      .then((d) => {
        if (!live) return;
        setDoc(d);
        setFailed(false);
      })
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, [uid, revision]);

  if (failed && !doc) return <Empty>The Passport could not be loaded. Check that the server is running.</Empty>;
  if (!doc) return <p className="text-sm text-ink-muted">Preparing the dossier. The written summary takes a few seconds the first time…</p>;
  if (!doc.record_strength.entries)
    return (
      <div className="space-y-3">
        <Empty>The Passport is built from her records. Record a few days of sales and expenses first, or load sample data below.</Empty>
        {onLoadDemo && (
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
        )}
      </div>
    );

  const { owner, record_strength: rs, cashflow, loan, narrative } = doc;
  const hasDemoData = (rs.sources.demo ?? 0) > 0;
  return (
    <article className="mx-auto max-w-3xl">
      <header className="passport-masthead mb-6 flex items-start justify-between gap-4">
        <div>
          <h3 className="text-2xl font-bold tracking-[-0.025em] text-ink">
            Nammakam Passport <span className="text-lg font-medium text-ink-muted" lang="te">నమ్మకం పాస్‌పోర్ట్</span>
          </h3>
          <p className="mt-1 text-sm text-ink-muted">Business profile and loan-readiness dossier, prepared {shortDate(doc.generated_on)}</p>
          {hasDemoData && (
            <span className="mt-2 inline-flex items-center gap-1.5 rounded border border-haldi/40 bg-haldi-wash px-2.5 py-0.5 text-xs font-medium text-haldi">
              <Database className="size-3" aria-hidden />
              Sample data (invented for demonstration)
            </span>
          )}
        </div>
        <button type="button" onClick={() => window.print()} className="no-print inline-flex shrink-0 items-center gap-1.5 rounded-md bg-ink px-3.5 py-2 text-sm font-medium text-white hover:bg-ink/90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand">
          <Printer className="size-4" aria-hidden />
          Print or save PDF
        </button>
      </header>

      <Section title="1. Owner and business">
        <dl className="grid grid-cols-2 gap-4 bg-white p-3.5 border-y border-rule sm:grid-cols-3">
          <Field label="Owner">
            {owner.name_en || owner.name} {owner.name_en && <span className="font-normal text-ink-muted" lang="te">({owner.name})</span>}
          </Field>
          <Field label="Business">
            {owner.business_en || owner.business} {owner.business_en && <span className="font-normal text-ink-muted" lang="te">({owner.business})</span>}
          </Field>
          <Field label="Location">{[owner.town_en || owner.town, owner.district_en, owner.state].filter(Boolean).join(", ")}</Field>
          <Field label="Years in business">{owner.years_in_business}</Field>
          <Field label="Runs from">{owner.place}</Field>
          <Field label="Self-help group member">{owner.shg_member}</Field>
        </dl>
      </Section>

      <Section
        title="2. Record strength"
        hint={rs.enough_history ? undefined : "Records cover a short period. A few more weeks of daily entries will make this document stronger."}
      >
        <dl className="grid grid-cols-2 gap-4 border-y border-rule bg-white p-3.5 sm:grid-cols-4">
          <Field label="Period covered">{rs.span_days} days</Field>
          <Field label="Days with entries">{rs.days_logged}</Field>
          <Field label="Entries">{rs.entries}</Field>
          <Field label="Confirmed by owner">{rs.confirmed_pct}%</Field>
        </dl>
      </Section>

      <Section title="3. Cash flow" hint="Monthly figures are 30-day averages over the period covered.">
        <dl className="mb-3 grid grid-cols-3 gap-4 border-y border-rule bg-white p-3.5">
          <Field label="Average monthly income">{inr(cashflow.monthly.income)}</Field>
          <Field label="Average monthly expenses">{inr(cashflow.monthly.expense)}</Field>
          <Field label="Average monthly surplus">{inr(cashflow.monthly.surplus)}</Field>
        </dl>
        <div className="overflow-x-auto border-y border-rule bg-white">
          <table className="w-full text-sm">
            <thead className="border-b border-rule bg-paper-alt">
              <tr>
                <th className={TH}>Week starting</th>
                <th className={`${TH} text-right`}>Income</th>
                <th className={`${TH} text-right`}>Expenses</th>
                <th className={`${TH} text-right`}>Surplus</th>
                <th className={`${TH} text-right`}>Cash received</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-rule/70">
              {cashflow.weeks.map((w) => (
                <tr key={w.start}>
                  <td className={TD}>
                    {shortDate(w.start)}
                    {!w.full && <span className="text-xs text-ink-muted"> (part week)</span>}
                  </td>
                  <td className={`${TD} text-right tabular-nums`}>{inr(w.income)}</td>
                  <td className={`${TD} text-right tabular-nums`}>{inr(w.expense)}</td>
                  <td className={`${TD} text-right font-semibold tabular-nums`}>{inr(w.surplus)}</td>
                  <td className={`${TD} text-right tabular-nums`}>{inr(w.cash_in)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {doc.receivables.total > 0 && (
          <p className="mt-2 text-sm text-ink-muted">
            Customers owe {inr(doc.receivables.total)} across {doc.receivables.count} accounts.
          </p>
        )}
      </Section>

      {loan && (
        <Section
          title="4. Loan request and repayment estimate"
          hint={`Instalment estimated at an assumed ${loan.rate_pct_assumed}% a year over ${loan.months} months. The lender sets the actual terms.`}
        >
          <dl className="grid grid-cols-2 gap-4 border-y border-rule bg-white p-3.5 sm:grid-cols-3">
            <Field label="Loan requested">{inr(loan.amount)}</Field>
            <Field label="Purpose">{loan.purpose}</Field>
            <Field label="Estimated instalment">{inr(loan.emi)} a month</Field>
            <Field label="Instalment as share of surplus">{loan.emi_pct_of_surplus == null ? "—" : `${loan.emi_pct_of_surplus}%`}</Field>
            <Field label="Surplus covers instalment">{loan.surplus_cover} times</Field>
            {loan.worst_month_surplus != null && <Field label="Surplus at weakest week's pace">{inr(loan.worst_month_surplus)} a month</Field>}
          </dl>
        </Section>
      )}

      <Section
        title="5. Project report"
        hint={
          narrative.generated_by === "gemini"
            ? "Written by AI from the figures above. Every number in it was checked against the records before it was accepted."
            : "Standard wording filled in from the figures above."
        }
      >
        <div className="max-w-[70ch] space-y-2.5 border-y border-rule bg-white p-4 text-sm leading-relaxed text-ink">
          <p>{narrative.business_overview}</p>
          <p>{narrative.products_and_customers}</p>
          {narrative.purpose_of_loan && <p>{narrative.purpose_of_loan}</p>}
          <p>{narrative.repayment_capacity}</p>
        </div>
      </Section>

      <Section title="6. Government schemes" hint="Matched by fixed rules against the cited official sources. Final eligibility is decided by the lender or the scheme office.">
        <ul className="border-y border-rule bg-white px-3.5">
          {doc.schemes.map((s) => (
            <SchemeBlock key={s.id} scheme={s} />
          ))}
        </ul>
      </Section>

      <Section title="7. Udyam registration draft" hint="A filled-in guide for the free Udyam form. Identity and bank details are entered by the owner herself.">
        <div className="overflow-x-auto border-y border-rule bg-white">
          <table className="w-full text-sm">
            <tbody className="divide-y divide-rule/70">
              {doc.udyam_draft.map((row) => (
                <tr key={row.label}>
                  <th scope="row" className={`${TD} w-2/5 text-left font-medium text-ink`}>
                    {row.label}
                  </th>
                  <td className={TD}>
                    {row.value == null ? <span className="text-ink-muted">to be filled</span> : typeof row.value === "number" ? inr(row.value) : row.value}
                    {row.note && <span className="mt-0.5 block text-xs text-ink-muted">{row.note}</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      <Section title="8. Documents to carry" hint="Commonly asked for a small business loan. The branch will confirm its own list.">
        <ul className="grid list-disc gap-x-6 gap-y-1 pl-5 text-sm text-ink sm:grid-cols-2">
          {doc.checklist.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </Section>

      <footer className="border-t-2 border-ink pt-3 text-xs leading-relaxed text-ink-muted">
        <ul className="list-disc space-y-0.5 pl-5">
          {doc.disclaimers.map((d) => (
            <li key={d}>{d}</li>
          ))}
        </ul>
      </footer>
    </article>
  );
}
