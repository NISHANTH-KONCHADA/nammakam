import { CheckCircle2, CircleHelp, FileText, MessageCircle, XCircle } from "lucide-react";
import type { ReactNode } from "react";
import { inr } from "../lib/format";
import type { Card, Rating, SchemeStatus, Verdict } from "../types";

const VERDICT: Record<Verdict, { label: string; tone: string }> = {
  go: { label: "ముందుకు వెళ్ళవచ్చు", tone: "bg-emerald-100 text-emerald-900" },
  caution: { label: "జాగ్రత్తగా ఆలోచించండి", tone: "bg-amber-100 text-amber-900" },
  wait: { label: "కొంత కాలం ఆగండి", tone: "bg-rose-100 text-rose-900" },
};
const RATING: Record<Rating, string> = {
  strong: "bg-emerald-100 text-emerald-900",
  okay: "bg-amber-100 text-amber-900",
  needs_work: "bg-rose-100 text-rose-900",
};

export function StatusIcon({ status }: { status: SchemeStatus }) {
  if (status === "eligible" || status === "done")
    return <CheckCircle2 className="size-4 shrink-0 text-emerald-600" aria-label="Fits" />;
  if (status === "check") return <CircleHelp className="size-4 shrink-0 text-amber-600" aria-label="To check" />;
  return <XCircle className="size-4 shrink-0 text-stone-500" aria-label="Does not fit" />;
}

function Frame({ children }: { children: ReactNode }) {
  return <div className="mt-2 rounded-lg border border-black/10 bg-white/70 p-2.5 text-[13px]">{children}</div>;
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-[11px] text-stone-500">{label}</dt>
      <dd className="font-semibold">{value}</dd>
    </div>
  );
}

function ShareLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className="mt-1.5 inline-flex items-center gap-1 rounded-full bg-brand px-3 py-1 text-xs font-medium text-white hover:bg-brand-dark"
    >
      <MessageCircle className="size-3.5" aria-hidden />
      {children}
    </a>
  );
}

/** Rich attachments under an assistant message. `onOpenPassport` opens the document panel. */
export function CardView({ card, onOpenPassport }: { card: Card; onOpenPassport: () => void }) {
  switch (card.type) {
    case "reminders":
      return (
        <div className="mt-2 space-y-2">
          {card.items.map((item) => (
            <Frame key={item.name}>
              <div className="flex justify-between font-semibold">
                <span>{item.name}</span>
                <span>{inr(item.amount)}</span>
              </div>
              <p className="mt-1 text-stone-700">{item.message}</p>
              <ShareLink href={item.share_url}>WhatsApp లో పంపండి</ShareLink>
            </Frame>
          ))}
        </div>
      );
    case "document":
      return (
        <button
          type="button"
          onClick={onOpenPassport}
          className="mt-2 flex w-full items-center gap-3 rounded-lg border border-black/10 bg-white p-2.5 text-left hover:bg-stone-50"
        >
          <span className="grid size-11 shrink-0 place-items-center rounded-md bg-rose-100 text-rose-700">
            <FileText className="size-6" aria-hidden />
          </span>
          <span className="min-w-0">
            <span className="block font-semibold">{card.title}</span>
            <span className="block text-xs text-stone-500">{card.subtitle}</span>
            {card.schemes.length > 0 && (
              <span className="mt-0.5 block truncate text-xs text-emerald-700">{card.schemes.join(" • ")}</span>
            )}
          </span>
        </button>
      );
    case "schemes":
      return (
        <Frame>
          <ul className="space-y-1.5">
            {card.items.map((s) => (
              <li key={s.id} className="flex items-start gap-2">
                <StatusIcon status={s.status} />
                <span className={s.status === "not_eligible" ? "text-stone-500" : ""}>{s.name_te}</span>
              </li>
            ))}
          </ul>
        </Frame>
      );
    case "decision":
      return (
        <Frame>
          <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${VERDICT[card.verdict].tone}`}>
            {VERDICT[card.verdict].label}
          </span>
          <dl className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1.5">
            <Stat label="ఖర్చు" value={inr(card.cost)} />
            <Stat label="నెల మిగులు" value={inr(card.monthly_surplus_now)} />
            {card.payback_months != null && <Stat label="డబ్బు తిరిగి వచ్చేది" value={`${card.payback_months} నెలలు`} />}
            {card.loan && <Stat label="నెల కిస్తీ (అంచనా)" value={inr(card.loan.emi)} />}
          </dl>
        </Frame>
      );
    case "feedback":
      return (
        <Frame>
          <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${RATING[card.rating]}`}>
            {card.rating_label}
          </span>
          {card.better_answer && (
            <p className="mt-1.5 text-stone-700">
              <span className="font-semibold">{card.better_label}: </span>“{card.better_answer}”
            </p>
          )}
        </Frame>
      );
    case "rehearsal_summary":
      return (
        <Frame>
          <ol className="space-y-1.5">
            {card.turns.map((turn, i) => (
              <li key={turn.question} className="flex items-start justify-between gap-2">
                <span className="text-stone-700">
                  {i + 1}. {turn.question}
                </span>
                <span className={`shrink-0 rounded-full px-2 py-0.5 text-[11px] font-semibold ${RATING[turn.rating]}`}>
                  {turn.rating_label}
                </span>
              </li>
            ))}
          </ol>
        </Frame>
      );
    case "akka":
      return (
        <Frame>
          <div className="flex items-center gap-2.5">
            <span className="grid size-10 place-items-center rounded-full bg-amber-200 font-bold text-amber-900" aria-hidden>
              {card.name[0]}
            </span>
            <div>
              <div className="font-semibold">{card.name} అక్క</div>
              <div className="text-xs text-stone-500">
                {card.business}, {card.town}
              </div>
            </div>
          </div>
          <p className="mt-1.5 text-stone-700">
            {card.scheme} {inr(card.amount)} ({card.year}): {card.used_for}
          </p>
          <p className="mt-0.5 text-[11px] font-medium text-amber-700">{card.sample_note}</p>
          <p className="mt-2 rounded-md bg-bubble-me p-2">{card.intro}</p>
          <ShareLink href={card.share_url}>WhatsApp లో పంపండి</ShareLink>
          <p className="mt-2 font-semibold">{card.ask_head}</p>
          <ul className="list-disc space-y-0.5 pl-5 text-stone-700">
            {card.questions.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ul>
        </Frame>
      );
  }
}
