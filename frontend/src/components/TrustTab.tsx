import { Database, Trash2 } from "lucide-react";
import type { Health, Overview } from "../types";
import { Metric, Section } from "./ui";

type Props = { overview: Overview; health: Health | null; busy: boolean; onLoadDemo: () => void; onDeleteAll: () => void };

const PRINCIPLES = [
  ["The AI listens; code does the sums.", "Gemini only copies what she said into fields. Every total, margin, instalment and average is calculated in code."],
  ["Every spoken number is checked.", "Before a reply is spoken, each number in it must match a computed figure. If not, it is rewritten once, then replaced by a fixed template."],
  ["She confirms what was heard.", "Each entry is read back to her. Entries stay marked as unconfirmed until she says yes, and she can undo them by voice."],
  ["Eligibility comes from rules, not from the AI.", "Scheme matching is written as explicit rules, each citing the official source and the date it was checked."],
  ["No score, no promise.", "Nammakam never rates her creditworthiness and never says a loan will be approved. The lender decides."],
  ["Only what is needed.", "Aadhaar, PAN and bank account numbers are never asked for. Details are shared with another person only after she agrees."],
];

/** How the prototype earns its name, with live counters, plus the controls over her data. */
export function TrustTab({ overview, health, busy, onLoadDemo, onDeleteAll }: Props) {
  const g = overview.guard;
  return (
    <>
      <Section title="Number guard, this conversation" hint="Replies written by the AI and how many passed the number check.">
        <div className="grid grid-cols-3 gap-4 py-1">
          <Metric label="Passed first time" value={String(g.phrase_ok ?? 0)} tone="text-brand" />
          <Metric label="Rewritten" value={String(g.phrase_rewritten ?? 0)} tone="text-haldi" />
          <Metric label="Replaced by template" value={String(g.phrase_fallback ?? 0)} tone="text-kumkuma" />
        </div>
      </Section>

      <Section title="How Nammakam stays trustworthy">
        <ul className="divide-y divide-rule/70 border-y border-rule bg-white">
          {PRINCIPLES.map(([title, body]) => (
            <li key={title} className="px-3.5 py-3">
              <p className="text-sm font-semibold text-ink">{title}</p>
              <p className="mt-0.5 max-w-[68ch] text-sm leading-relaxed text-ink-muted">{body}</p>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Consent log" hint="Each time she was asked before her details were shared.">
        {overview.consents.length === 0 ? (
          <p className="text-sm text-ink-muted">Nothing has been shared with anyone.</p>
        ) : (
          <ul className="divide-y divide-rule/70 border-y border-rule bg-white text-sm">
            {overview.consents.map((c, i) => (
              <li key={`${c.created_at}-${i}`} className="flex justify-between px-3.5 py-2">
                <span className="text-ink">{c.purpose.replaceAll("_", " ")}</span>
                <span className={c.granted ? "font-medium text-brand" : "font-medium text-ink-muted"}>{c.granted ? "Agreed" : "Declined"}</span>
              </li>
            ))}
          </ul>
        )}
      </Section>

      {health && (
        <Section title="AI services in use">
          <dl className="grid grid-cols-[11rem_1fr] gap-y-1.5 border-y border-rule bg-white px-3.5 py-3 text-sm">
            <dt className="text-ink-muted">Speech to text</dt>
            <dd className="text-ink">Sarvam {health.stt_model}</dd>
            <dt className="text-ink-muted">Text to speech</dt>
            <dd className="text-ink">Sarvam {health.tts_model}</dd>
            <dt className="text-ink-muted">Understanding and writing</dt>
            <dd className="text-ink">{health.fast_models.join(", ")}</dd>
            <dt className="text-ink-muted">Bill photos</dt>
            <dd className="text-ink">{health.smart_models.join(", ")}</dd>
          </dl>
        </Section>
      )}

      <Section title="Her data" hint="Sample data is invented and labelled as such. Deleting removes messages, voice notes, photos, records and profile.">
        <div className="flex flex-wrap gap-2">
          <button type="button" disabled={busy} onClick={onLoadDemo} className="inline-flex items-center gap-1.5 rounded-md border border-ink/25 bg-white px-3.5 py-2 text-sm font-medium text-ink hover:bg-paper-alt disabled:opacity-50">
            <Database className="size-4" aria-hidden />
            Load sample data (Lakshmi, 6 weeks)
          </button>
          <button type="button" disabled={busy} onClick={onDeleteAll} className="inline-flex items-center gap-1.5 rounded-md border border-kumkuma/40 bg-white px-3.5 py-2 text-sm font-medium text-kumkuma hover:bg-[#fbeee9] disabled:opacity-50">
            <Trash2 className="size-4" aria-hidden />
            Delete all data
          </button>
        </div>
      </Section>
    </>
  );
}
