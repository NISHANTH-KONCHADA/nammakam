import { ExternalLink, Printer } from "lucide-react";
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
      <dt className="text-xs text-stone-500">{label}</dt>
      <dd className="text-sm font-medium">{children == null || children === "" ? "—" : children}</dd>
    </div>
  );
}

function SchemeBlock({ scheme }: { scheme: Scheme }) {
  return (
    <li className="break-inside-avoid rounded-lg border border-stone-200 bg-white p-3">
      <div className="flex items-start gap-2">
        <StatusIcon status={scheme.status} />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold">
            {scheme.name} <span className="font-normal text-stone-500" lang="te">({scheme.name_te})</span>
          </p>
          <p className="text-xs font-medium text-stone-600">
            {STATUS[scheme.status]} · {scheme.headline}
          </p>
        </div>
      </div>
      <ul className="mt-2 list-disc space-y-0.5 pl-9 text-sm text-stone-700">
        {scheme.reasons.map((r) => (
          <li key={r}>{r}</li>
        ))}
      </ul>
      {scheme.to_confirm.length > 0 && (
        <div className="mt-2 pl-6 text-sm">
          <p className="text-xs font-semibold text-stone-500">To confirm at the bank or centre</p>
          <ul className="list-disc space-y-0.5 pl-5 text-stone-700">
            {scheme.to_confirm.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
        </div>
      )}
      {scheme.next_step && <p className="mt-2 pl-6 text-sm text-amber-800">{scheme.next_step}</p>}
      {scheme.status !== "not_eligible" && <p className="mt-2 pl-6 text-sm text-stone-600">How to apply: {scheme.apply}</p>}
      <p className="mt-2 pl-6 text-xs text-stone-500">
        Source:{" "}
        <a href={scheme.source.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-0.5 text-brand underline">
          {scheme.source.title}
          <ExternalLink className="size-3" aria-hidden />
        </a>{" "}
        · checked {shortDate(scheme.verified_on)}
      </p>
    </li>
  );
}

/** The bank-facing document. Printing the page prints only this. */
export function PassportView({ uid, revision }: { uid: string; revision: number }) {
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
  if (!doc) return <p className="text-sm text-stone-500">Preparing the report. The written summary takes a few seconds the first time…</p>;
  if (!doc.record_strength.entries)
    return <Empty>The Passport is built from her records. Record a few days of sales and expenses first, or load the sample data from the Trust tab.</Empty>;

  const { owner, record_strength: rs, cashflow, loan, narrative } = doc;
  return (
    <article className="mx-auto max-w-3xl">
      <header className="mb-4 flex items-start justify-between gap-3 border-b-2 border-brand pb-3">
        <div>
          <h3 className="text-xl font-bold text-brand-dark">
            Nammakam Passport <span className="font-medium" lang="te">· నమ్మకం పాస్‌పోర్ట్</span>
          </h3>
          <p className="text-sm text-stone-600">Business profile and loan-readiness summary · prepared {shortDate(doc.generated_on)}</p>
        </div>
        <button type="button" onClick={() => window.print()} className="no-print inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-brand px-3 py-2 text-sm font-medium text-white hover:bg-brand-dark">
          <Printer className="size-4" aria-hidden />
          Print / Save PDF
        </button>
      </header>

      <Section title="1. Owner and business">
        <dl className="grid grid-cols-2 gap-3 rounded-lg border border-stone-200 bg-white p-3 sm:grid-cols-3">
          <Field label="Owner">
            {owner.name_en || owner.name} {owner.name_en && <span className="font-normal text-stone-500" lang="te">({owner.name})</span>}
          </Field>
          <Field label="Business">
            {owner.business_en || owner.business} {owner.business_en && <span className="font-normal text-stone-500" lang="te">({owner.business})</span>}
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
        <dl className="grid grid-cols-2 gap-3 rounded-lg border border-stone-200 bg-white p-3 sm:grid-cols-4">
          <Field label="Period covered">{rs.span_days} days</Field>
          <Field label="Days with entries">{rs.days_logged}</Field>
          <Field label="Entries">{rs.entries}</Field>
          <Field label="Confirmed by owner">{rs.confirmed_pct}%</Field>
        </dl>
      </Section>

      <Section title="3. Cash flow" hint="Monthly figures are 30-day averages over the period covered.">
        <dl className="mb-2 grid grid-cols-3 gap-3 rounded-lg border border-stone-200 bg-white p-3">
          <Field label="Average monthly income">{inr(cashflow.monthly.income)}</Field>
          <Field label="Average monthly expenses">{inr(cashflow.monthly.expense)}</Field>
          <Field label="Average monthly surplus">{inr(cashflow.monthly.surplus)}</Field>
        </dl>
        <div className="overflow-x-auto rounded-lg border border-stone-200 bg-white">
          <table className="w-full text-sm">
            <thead className="border-b border-stone-200 bg-stone-50">
              <tr>
                <th className={TH}>Week starting</th>
                <th className={`${TH} text-right`}>Income</th>
                <th className={`${TH} text-right`}>Expenses</th>
                <th className={`${TH} text-right`}>Surplus</th>
                <th className={`${TH} text-right`}>Cash received</th>
              </tr>
            </thead>
            <tbody>
              {cashflow.weeks.map((w) => (
                <tr key={w.start} className="border-b border-stone-100 last:border-0">
                  <td className={TD}>
                    {shortDate(w.start)}
                    {!w.full && <span className="text-xs text-stone-500"> (part week)</span>}
                  </td>
                  <td className={`${TD} text-right tabular-nums`}>{inr(w.income)}</td>
                  <td className={`${TD} text-right tabular-nums`}>{inr(w.expense)}</td>
                  <td className={`${TD} text-right font-medium tabular-nums`}>{inr(w.surplus)}</td>
                  <td className={`${TD} text-right tabular-nums`}>{inr(w.cash_in)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {doc.receivables.total > 0 && (
          <p className="mt-2 text-sm text-stone-600">
            Customers owe {inr(doc.receivables.total)} across {doc.receivables.count} accounts.
          </p>
        )}
      </Section>

      {loan && (
        <Section
          title="4. Loan request and repayment estimate"
          hint={`Instalment estimated at an assumed ${loan.rate_pct_assumed}% a year over ${loan.months} months. The lender sets the actual terms.`}
        >
          <dl className="grid grid-cols-2 gap-3 rounded-lg border border-stone-200 bg-white p-3 sm:grid-cols-3">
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
        <div className="space-y-2 rounded-lg border border-stone-200 bg-white p-3 text-sm leading-relaxed">
          <p>{narrative.business_overview}</p>
          <p>{narrative.products_and_customers}</p>
          {narrative.purpose_of_loan && <p>{narrative.purpose_of_loan}</p>}
          <p>{narrative.repayment_capacity}</p>
        </div>
      </Section>

      <Section title="6. Government schemes" hint="Matched by fixed rules against the cited official sources. Final eligibility is decided by the lender or the scheme office.">
        <ul className="space-y-2">
          {doc.schemes.map((s) => (
            <SchemeBlock key={s.id} scheme={s} />
          ))}
        </ul>
      </Section>

      <Section title="7. Udyam registration draft" hint="A filled-in guide for the free Udyam form. Identity and bank details are entered by the owner herself.">
        <div className="overflow-x-auto rounded-lg border border-stone-200 bg-white">
          <table className="w-full text-sm">
            <tbody>
              {doc.udyam_draft.map((row) => (
                <tr key={row.label} className="border-b border-stone-100 last:border-0">
                  <th scope="row" className={`${TD} w-2/5 text-left font-medium`}>
                    {row.label}
                  </th>
                  <td className={TD}>
                    {row.value == null ? <span className="text-stone-500">to be filled</span> : typeof row.value === "number" ? inr(row.value) : row.value}
                    {row.note && <span className="block text-xs text-stone-500">{row.note}</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      <Section title="8. Documents to carry" hint="Commonly asked for a small business loan. The branch will confirm its own list.">
        <ul className="grid list-disc gap-x-6 gap-y-0.5 pl-5 text-sm sm:grid-cols-2">
          {doc.checklist.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </Section>

      <footer className="border-t border-stone-200 pt-3 text-xs text-stone-500">
        <ul className="list-disc space-y-0.5 pl-5">
          {doc.disclaimers.map((d) => (
            <li key={d}>{d}</li>
          ))}
        </ul>
      </footer>
    </article>
  );
}
