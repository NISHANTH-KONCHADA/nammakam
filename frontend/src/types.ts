// Shapes returned by the API (see backend/app/conversation.py, passport.py and main.py).

export type Button = { label: string; action: string };

export type ReminderItem = { name: string; amount: number; days: number; message: string; share_url: string };
export type SchemeBrief = { id: string; name: string; name_te: string; status: SchemeStatus; headline: string };
export type SchemeStatus = "eligible" | "check" | "not_eligible" | "done";
export type Rating = "strong" | "okay" | "needs_work";
export type Verdict = "go" | "caution" | "wait";

export type Card =
  | { type: "reminders"; items: ReminderItem[] }
  | { type: "document"; title: string; subtitle: string; schemes: string[] }
  | { type: "schemes"; items: SchemeBrief[] }
  | {
      type: "decision";
      what: string;
      cost: number;
      verdict: Verdict;
      monthly_surplus_now: number;
      payback_months?: number;
      loan?: { emi: number; months: number; rate_pct_assumed: number; emi_pct_of_surplus: number | null };
    }
  | { type: "feedback"; rating: Rating; rating_label: string; better_label: string; better_answer: string }
  | { type: "rehearsal_summary"; turns: { question: string; rating: Rating; rating_label: string }[] }
  | {
      type: "akka";
      name: string;
      business: string;
      town: string;
      scheme: string;
      amount: number;
      year: number;
      used_for: string;
      sample_note: string;
      intro: string;
      ask_head: string;
      questions: string[];
      share_url: string;
    };

export type Message = {
  id: string;
  role: "user" | "bot";
  kind: "text" | "audio" | "image";
  text: string | null;
  created_at: string;
  buttons: Button[];
  cards: Card[];
  persona: "manager" | null;
  media_url?: string;
  audio_url?: string;
};

export type SendResult = { user_message: Message; bot_messages: Message[]; reset: boolean };

export type Totals = {
  income: number;
  expense: number;
  equipment: number;
  cash_in: number;
  surplus: number;
  net_cash: number;
};
export type Week = Totals & { start: string; end: string; full: boolean };

export type Transaction = {
  id: string;
  kind: "sale" | "expense" | "credit_given" | "payment_received" | "asset_purchase";
  item: string | null;
  quantity: number | null;
  unit_price: number | null;
  amount: number;
  credit_amount: number;
  counterparty: string | null;
  category: string | null;
  txn_date: string;
  status: "pending" | "confirmed";
  source: "voice" | "text" | "photo" | "demo";
  note: string | null;
  evidence: string | null;
};

export type Product = {
  name: string;
  price: number | null;
  unit_cost: number | null;
  units_sold: number;
  income: number;
  components: { name: string; cost: number }[];
  margin?: number;
  margin_pct?: number;
  suggested_price?: number;
  raise_by?: number;
};

export type Receivable = { name: string; amount: number; since: string; days: number };

export type Stats = {
  entries: number;
  first_date: string | null;
  span_days: number;
  days_logged: number;
  confirmed_pct: number;
  sources: Record<string, number>;
  monthly_income: number;
  monthly_expense: number;
  monthly_surplus: number;
  worst_week_surplus: number | null;
  enough_history: boolean;
};

export type Overview = {
  profile: Record<string, string | number | undefined>;
  today: Totals;
  stats: Stats;
  totals: Totals;
  weeks: Week[];
  receivables: Receivable[];
  products: Product[];
  transactions: Transaction[];
  guard: Record<string, number>;
  consents: { purpose: string; granted: boolean; created_at: string }[];
  missing_profile: string[];
};

export type Scheme = SchemeBrief & {
  kind: "loan" | "registration";
  summary: string;
  apply: string;
  reasons: string[];
  to_confirm: string[];
  missing: string[];
  next_step: string | null;
  source: { title: string; url: string };
  verified_on: string;
};

export type Passport = {
  generated_on: string;
  owner: {
    name?: string;
    name_en?: string;
    business?: string;
    business_en?: string;
    town?: string;
    town_en?: string;
    district_en?: string;
    state?: string;
    area_type?: string;
    place?: string;
    years_in_business?: number;
    shg_member?: string;
  };
  record_strength: Pick<
    Stats,
    "entries" | "first_date" | "span_days" | "days_logged" | "confirmed_pct" | "sources" | "enough_history"
  >;
  cashflow: { weeks: Week[]; totals: Totals; monthly: { income: number; expense: number; surplus: number } };
  receivables: { total: number; count: number };
  products: Product[];
  loan: null | {
    amount: number;
    purpose?: string;
    rate_pct_assumed: number;
    months: number;
    emi: number;
    monthly_surplus: number;
    emi_pct_of_surplus: number | null;
    surplus_cover: number;
    worst_month_surplus?: number;
  };
  narrative: {
    generated_by: "gemini" | "template";
    business_overview: string;
    products_and_customers: string;
    purpose_of_loan: string;
    repayment_capacity: string;
  };
  schemes: Scheme[];
  udyam_draft: { label: string; value: string | number | null; note: string | null }[];
  checklist: string[];
  disclaimers: string[];
};

export type Health = {
  gemini_key: boolean;
  sarvam_key: boolean;
  fast_models: string[];
  smart_models: string[];
  stt_model: string;
  tts_model: string;
};
