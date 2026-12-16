"""Pure ledger maths. No I/O and no AI: every number the founder sees is computed here."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from math import ceil

KINDS = ("sale", "expense", "credit_given", "payment_received", "asset_purchase")
UNKNOWN = "?"
LOW_MARGIN_PCT = 15       # below this share of the price, a product is flagged
ASSUMED_RATE_PCT = 12     # illustrative interest rate; the lender sets the real one


def _d(s: str) -> date:
    return date.fromisoformat(s)


def _pos(v) -> float | None:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return round(v, 2) if v > 0 else None


def normalise(raw: dict, today: str) -> dict | None:
    """Turn one model-extracted item into a storable transaction. The model extracts; code multiplies."""
    kind = raw.get("kind")
    if kind not in KINDS:
        return None
    qty, unit, stated = _pos(raw.get("quantity")), _pos(raw.get("unit_price")), _pos(raw.get("amount"))
    credit, paid = _pos(raw.get("credit_amount")), _pos(raw.get("paid_amount"))
    computed = round(qty * unit, 2) if qty and unit else None
    amount = stated or computed or unit or (credit if kind == "sale" else None)
    if not amount:
        return None
    note = f"mismatch:{computed:g}" if stated and computed and abs(stated - computed) > 1 else None
    if kind != "sale":
        credit = 0
    elif credit is None:
        credit = max(amount - paid, 0) if paid else 0
    credit = min(credit, amount)
    txn_date = today
    try:
        if 0 <= (_d(today) - _d(raw.get("date") or "")).days <= 400:
            txn_date = raw["date"]
    except ValueError:
        pass
    text = lambda k: (str(raw.get(k) or "").strip() or None)
    return {"kind": kind, "item": text("item"), "quantity": qty, "unit_price": unit, "amount": amount,
            "credit_amount": credit, "counterparty": text("counterparty"),
            "category": text("category") if kind == "expense" else None, "txn_date": txn_date, "note": note,
            "evidence": text("quote")}


def totals(txns: list[dict], start: str | None = None, end: str | None = None) -> dict:
    """Income, expense and cash movement for transactions dated within [start, end]."""
    t = {"income": 0.0, "expense": 0.0, "equipment": 0.0, "cash_in": 0.0}
    for x in txns:
        if (start and x["txn_date"] < start) or (end and x["txn_date"] > end):
            continue
        if x["kind"] == "sale":
            t["income"] += x["amount"]
            t["cash_in"] += x["amount"] - x["credit_amount"]
        elif x["kind"] == "credit_given":  # dues on a sale already counted: cash not yet in hand
            t["cash_in"] -= x["amount"]
        elif x["kind"] == "payment_received":
            t["cash_in"] += x["amount"]
        elif x["kind"] == "expense":
            t["expense"] += x["amount"]
        elif x["kind"] == "asset_purchase":
            t["equipment"] += x["amount"]
    t["surplus"] = t["income"] - t["expense"]
    t["net_cash"] = t["cash_in"] - t["expense"] - t["equipment"]
    return {k: round(v) for k, v in t.items()}


def receivables(txns: list[dict], as_of: str) -> list[dict]:
    """Who owes the founder money (baaki): credit given minus payments received, largest first."""
    balance: dict[str, float] = defaultdict(float)
    since: dict[str, str] = {}
    for x in sorted(txns, key=lambda x: x["txn_date"]):
        who = x.get("counterparty") or UNKNOWN
        due = x["amount"] if x["kind"] == "credit_given" else x["credit_amount"] if x["kind"] == "sale" else 0
        if due > 0:
            if balance[who] <= 0:
                since[who] = x["txn_date"]
            balance[who] += due
        elif x["kind"] == "payment_received":
            balance[who] = max(0.0, balance[who] - x["amount"])
    out = [{"name": who, "amount": round(b), "since": since[who], "days": (_d(as_of) - _d(since[who])).days}
           for who, b in balance.items() if b >= 1]
    return sorted(out, key=lambda r: -r["amount"])


def weekly_series(txns: list[dict], as_of: str) -> list[dict]:
    """Seven-day buckets from the first record to `as_of`. The last bucket may be partial (full=False)."""
    if not txns:
        return []
    start, last = _d(min(x["txn_date"] for x in txns)), _d(as_of)
    weeks = []
    while start <= last:
        end = start + timedelta(days=6)
        weeks.append({"start": start.isoformat(), "end": min(end, last).isoformat(), "full": end <= last,
                      **totals(txns, start.isoformat(), end.isoformat())})
        start = end + timedelta(days=1)
    return weeks


def stats(txns: list[dict], as_of: str) -> dict:
    """Record strength and 30-day-equivalent averages over the whole recorded span."""
    if not txns:
        return {"entries": 0, "span_days": 0, "days_logged": 0, "confirmed_pct": 0, "sources": {},
                "monthly_income": 0, "monthly_expense": 0, "monthly_surplus": 0, "worst_week_surplus": None,
                "enough_history": False, "first_date": None}
    first = min(x["txn_date"] for x in txns)
    span = max((_d(as_of) - _d(first)).days + 1, 1)
    t = totals(txns)
    full_weeks = [w["surplus"] for w in weekly_series(txns, as_of) if w["full"]]
    days_logged = len({x["txn_date"] for x in txns})
    return {"entries": len(txns), "first_date": first, "span_days": span, "days_logged": days_logged,
            "confirmed_pct": round(100 * sum(x["status"] == "confirmed" for x in txns) / len(txns)),
            "sources": dict(Counter(x["source"] for x in txns)),
            "monthly_income": round(t["income"] / span * 30), "monthly_expense": round(t["expense"] / span * 30),
            "monthly_surplus": round(t["surplus"] / span * 30),
            "worst_week_surplus": min(full_weeks) if full_weeks else None,
            "enough_history": span >= 28 and days_logged >= 12}


def product_margins(products: list[dict], txns: list[dict]) -> list[dict]:
    """Per-product margin from the declared making cost, with a suggested price when the margin is thin."""
    sold: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for x in txns:
        if x["kind"] == "sale" and x.get("item"):
            sold[x["item"]][0] += x.get("quantity") or 0
            sold[x["item"]][1] += x["amount"]
    out = []
    for p in products:
        units, income = sold.get(p["name"], (0.0, 0.0))
        price = p.get("price") or (income / units if units else None)
        row = {"name": p["name"], "price": round(price) if price else None,
               "unit_cost": round(p["unit_cost"]) if p.get("unit_cost") is not None else None,
               "units_sold": round(units), "income": round(income), "components": p.get("components") or []}
        if row["price"] and row["unit_cost"] is not None:
            row["margin"] = row["price"] - row["unit_cost"]
            row["margin_pct"] = round(row["margin"] / row["price"] * 100)
            if row["margin_pct"] < LOW_MARGIN_PCT:
                row["suggested_price"] = ceil(row["unit_cost"] / (1 - LOW_MARGIN_PCT / 100) / 10) * 10
                row["raise_by"] = row["suggested_price"] - row["price"]
        out.append(row)
    return sorted(out, key=lambda r: r.get("margin", 10 ** 9))


def emi(principal: float, annual_rate_pct: float, months: int) -> int:
    """Equated monthly instalment, rounded up to the next rupee."""
    r = annual_rate_pct / 1200
    if r == 0:
        return ceil(principal / months)
    f = (1 + r) ** months
    return ceil(principal * r * f / (f - 1))


def loan_terms(amount: float) -> dict:
    """Illustrative terms used for planning only; clearly labelled as assumptions wherever shown."""
    months = 24 if amount <= 50_000 else 36 if amount <= 500_000 else 60
    return {"amount": round(amount), "rate_pct_assumed": ASSUMED_RATE_PCT, "months": months,
            "emi": emi(amount, ASSUMED_RATE_PCT, months)}


def repayment(amount: float, st: dict) -> dict:
    """Loan terms plus how the instalment compares with the recorded monthly surplus."""
    loan = loan_terms(amount)
    surplus = st["monthly_surplus"]
    loan["monthly_surplus"] = surplus
    loan["emi_pct_of_surplus"] = round(loan["emi"] / surplus * 100) if surplus > 0 else None
    loan["surplus_cover"] = round(surplus / loan["emi"], 1) if surplus > 0 else 0
    if st.get("worst_week_surplus") is not None:
        loan["worst_month_surplus"] = round(st["worst_week_surplus"] * 30 / 7)
    return loan


def decision_test(cost: float, extra_income: float | None, extra_cost: float | None, funding: str,
                  st: dict, receivable_total: float) -> dict:
    """Pressure-test a spending decision against the founder's own records.

    The thresholds (payback within 12 or 24 months, instalment within 40% or 60% of surplus) are
    rule-of-thumb heuristics chosen for this prototype, not a lender's policy.
    """
    surplus = st["monthly_surplus"]
    facts: dict = {"cost": round(cost), "monthly_surplus_now": surplus, "days_of_records": st["span_days"],
                   "funding": funding}
    flags: list[str] = []
    payback = None
    if extra_income is not None:
        gain = round(extra_income - (extra_cost or 0))
        facts["extra_monthly_gain"] = gain
        if gain > 0:
            payback = facts["payback_months"] = ceil(cost / gain)
        else:
            flags.append("no_gain")
    if surplus > 0:
        facts["months_of_surplus_needed"] = ceil(cost / surplus)
    else:
        flags.append("no_surplus")
    emi_pct = None
    if funding != "cash":
        loan = repayment(cost, st)
        facts["loan"] = {k: loan[k] for k in ("emi", "months", "rate_pct_assumed", "emi_pct_of_surplus")}
        emi_pct = loan["emi_pct_of_surplus"]
        if "worst_month_surplus" in loan:
            facts["worst_month_surplus"] = loan["worst_month_surplus"]
            if loan["emi"] > loan["worst_month_surplus"]:
                flags.append("emi_exceeds_worst_month")
    if receivable_total > 0:
        facts["baaki_to_collect"] = round(receivable_total)
        facts["baaki_pct_of_cost"] = round(receivable_total / cost * 100)
    if not st["enough_history"]:
        flags.append("thin_records")

    if "no_gain" in flags or "no_surplus" in flags:
        verdict = "wait"
    elif funding == "cash" or emi_pct is None:
        months = facts["months_of_surplus_needed"]
        fast, slow = (payback or months) <= 12, (payback or months) <= 24
        verdict = "go" if months <= 6 and fast else "caution" if months <= 12 and slow else "wait"
    else:
        risky = "emi_exceeds_worst_month" in flags
        if emi_pct <= 40 and not risky and (payback is None or payback <= 12):
            verdict = "go"
        elif emi_pct <= 60 and (payback is None or payback <= 24):
            verdict = "caution"
        else:
            verdict = "wait"
    if verdict == "go" and "thin_records" in flags:
        verdict = "caution"
    return {**facts, "flags": flags, "verdict": verdict}
