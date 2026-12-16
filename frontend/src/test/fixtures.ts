import type { Message, Overview, Passport } from "../types";

const TOTALS = { income: 0, expense: 0, equipment: 0, cash_in: 0, surplus: 0, net_cash: 0 };

export const bot = (id: string, text: string, extra: Partial<Message> = {}): Message => ({
  id,
  role: "bot",
  kind: "text",
  text,
  created_at: "2026-12-12T10:00:00+05:30",
  buttons: [],
  cards: [],
  persona: null,
  audio_url: `/api/messages/${id}/audio`,
  ...extra,
});

export const user = (id: string, text: string): Message => ({ ...bot(id, text), role: "user", audio_url: undefined });

export const GREETING = bot("m1", "నమస్కారం! నేను నమ్మకం");

export const EMPTY_OVERVIEW: Overview = {
  profile: {},
  today: TOTALS,
  stats: {
    entries: 0,
    first_date: null,
    span_days: 0,
    days_logged: 0,
    confirmed_pct: 0,
    sources: {},
    monthly_income: 0,
    monthly_expense: 0,
    monthly_surplus: 0,
    worst_week_surplus: null,
    enough_history: false,
  },
  totals: TOTALS,
  weeks: [],
  receivables: [],
  products: [],
  transactions: [],
  guard: {},
  consents: [],
  missing_profile: [],
};

export const PASSPORT: Passport = {
  generated_on: "2026-12-12",
  owner: { name: "లక్ష్మి", name_en: "Lakshmi", business: "టైలరింగ్", business_en: "Tailoring", town_en: "Siddipet", state: "Telangana", years_in_business: 6, place: "home", shg_member: "yes" },
  record_strength: { entries: 195, first_date: "2026-10-31", span_days: 43, days_logged: 38, confirmed_pct: 100, sources: { demo: 195 }, enough_history: true },
  cashflow: {
    weeks: [{ ...TOTALS, start: "2026-10-31", end: "2026-11-06", full: true, income: 7000, expense: 2719, surplus: 4281, cash_in: 7000 }],
    totals: TOTALS,
    monthly: { income: 28814, expense: 15472, surplus: 13342 },
  },
  receivables: { total: 1350, count: 3 },
  products: [],
  loan: { amount: 50000, purpose: "Second sewing machine", rate_pct_assumed: 12, months: 24, emi: 2354, monthly_surplus: 13342, emi_pct_of_surplus: 18, surplus_cover: 5.7 },
  narrative: { generated_by: "gemini", business_overview: "Lakshmi runs a tailoring business.", products_and_customers: "She sells blouses.", purpose_of_loan: "For a machine.", repayment_capacity: "Surplus covers the instalment." },
  schemes: [
    {
      id: "mudra", name: "Pradhan Mantri MUDRA Yojana (PMMY)", name_te: "ప్రధాన మంత్రి ముద్ర యోజన", status: "eligible", headline: "Shishu: up to ₹50,000", kind: "loan",
      summary: "", apply: "At a bank.", reasons: ["Non-farm micro enterprise"], to_confirm: ["Not a defaulter"], missing: [], next_step: null,
      source: { title: "Department of Financial Services", url: "https://financialservices.gov.in/pradhan-mantri-mudra-yojana-pmmy" }, verified_on: "2026-12-12",
    },
  ],
  udyam_draft: [
    { label: "Year of starting the business", value: "2020", note: "Approximate" },
    { label: "Turnover (yearly estimate)", value: 345768, note: null },
    { label: "PAN", value: null, note: "To be entered by the owner at the centre." },
  ],
  checklist: ["Aadhaar card"],
  disclaimers: ["This document is not a credit score."],
};
