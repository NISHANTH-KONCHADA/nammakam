import type { ReactNode } from "react";

/** Shared ledger building blocks for the open khata panel. */

export function Section({ title, hint, children }: { title: string; hint?: string; children: ReactNode }) {
  return (
    <section className="mb-6 border-t border-rule pt-4 first-of-type:border-t-0 first-of-type:pt-0">
      <h3 className="break-after-avoid text-[15px] font-semibold tracking-[-0.015em] text-ink">{title}</h3>
      {hint && <p className="mt-0.5 max-w-[78ch] break-after-avoid text-xs leading-relaxed text-ink-muted">{hint}</p>}
      <div className="mt-2.5">{children}</div>
    </section>
  );
}

export function Metric({ label, value, tone = "text-ink" }: { label: string; value: string; tone?: string }) {
  return (
    <div className="border-l-2 border-rule pl-3 py-0.5">
      <div className="text-xs text-ink-muted">{label}</div>
      <div className={`mt-0.5 text-xl font-semibold tracking-[-0.02em] tabular-nums ${tone}`}>{value}</div>
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="max-w-[64ch] rounded-md border border-dashed border-rule bg-white/70 p-4 text-sm leading-relaxed text-ink-muted">{children}</p>;
}

export const TH = "px-2.5 py-2 text-left text-xs font-medium text-ink-muted";
export const TD = "px-2.5 py-2 align-top text-ink";
