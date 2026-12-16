import type { ReactNode } from "react";

/** Small shared building blocks for the records panel. */

export function Section({ title, hint, children }: { title: string; hint?: string; children: ReactNode }) {
  return (
    <section className="mb-5">
      <h3 className="break-after-avoid text-sm font-semibold text-stone-900">{title}</h3>
      {hint && <p className="mt-0.5 break-after-avoid text-xs text-stone-500">{hint}</p>}
      <div className="mt-2">{children}</div>
    </section>
  );
}

export function Metric({ label, value, tone = "" }: { label: string; value: string; tone?: string }) {
  return (
    <div className="rounded-lg border border-stone-200 bg-white p-3">
      <div className="text-xs text-stone-500">{label}</div>
      <div className={`mt-0.5 text-lg font-semibold tabular-nums ${tone}`}>{value}</div>
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="rounded-lg border border-dashed border-stone-300 bg-white p-4 text-sm text-stone-500">{children}</p>;
}

export const TH = "px-2 py-1.5 text-left text-xs font-medium text-stone-500";
export const TD = "px-2 py-1.5 align-top";
