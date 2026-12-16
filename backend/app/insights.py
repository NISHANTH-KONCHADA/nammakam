"""Telusuko: what the founder's own numbers say, and the single most useful thing to do next."""
from datetime import date, timedelta

from . import ledger, store
from .te import inr

OVERDUE_DAYS = 14

BRIEF_TASK = """Give her a short spoken update on how her business is doing, using FACTS.
Say the last 7 days' sales (income), expenses and what was left (surplus). If previous_7_days is present, say in \
words whether this week is better or worse, without computing a difference.
Then give exactly one piece of advice from FACTS.action:
- raise_price: she loses (loss_per_unit) or keeps only (margin_per_unit) that much on each unit of the product, \
so she should raise the price by raise_by, to suggested_price.
- collect_baaki: that customer's dues have been pending for days_pending days; she should remind them.
- tell_making_cost: ask her to say what it costs to make one unit of that product, so you can work out the profit.
- keep_logging: encourage her to keep recording every day."""

DECISION_TASK = """She asked whether to spend money on FACTS.what. Answer with the verdict in FACTS.verdict: \
"go" means she can go ahead, "caution" means it is possible but she must be careful, "wait" means it is better \
to wait for now.
Explain with her own numbers from FACTS: the cost, what is left each month (monthly_surplus_now), payback_months \
if present, and for a loan the monthly instalment (loan.emi) and its share of her surplus (loan.emi_pct_of_surplus).
Mention each flag that is present, in plain words: thin_records = her records cover only days_of_records days, so \
this is a rough view. emi_exceeds_worst_month = in her weakest month what is left would not cover the instalment. \
no_surplus = right now nothing is left after expenses. no_gain = it would not bring in more than it costs each month.
If baaki_to_collect is present, say that collecting those dues would cover baaki_pct_of_cost percent of the cost.
If there is a loan, say the interest rate is only an assumption. End by saying the decision is hers."""

ADVICE_TASK = """She asked the QUESTION in FACTS. Answer as a practical business mentor who knows small-town \
India. Give two or three concrete things she can do this week that fit her trade and place. Do not give generic \
theory. Do not mention any number that is not in FACTS."""
ADVICE_FALLBACK = "ఈ ప్రశ్నకు ఇప్పుడు సరైన జవాబు చెప్పలేకపోతున్నాను. కాసేపటి తర్వాత మళ్ళీ అడగండి."


def snapshot(user_id: str) -> dict:
    """Everything computed from the ledger; shared by the chat, the side panel and the Passport."""
    txns, today = store.list_transactions(user_id), store.today()
    return {"today": today, "txns": txns, "stats": ledger.stats(txns, today),
            "weeks": ledger.weekly_series(txns, today), "receivables": ledger.receivables(txns, today),
            "products": ledger.product_margins(store.list_products(user_id), txns), "totals": ledger.totals(txns)}


def _action(snap: dict) -> dict:
    """Pick the one next step by fixed priority: fix a losing price, then collect old dues, then learn costs."""
    weak = [p for p in snap["products"] if "raise_by" in p]
    if weak:
        p = weak[0]
        return {"type": "raise_price", "product": p["name"], "price": p["price"], "making_cost": p["unit_cost"],
                ("loss_per_unit" if p["margin"] < 0 else "margin_per_unit"): abs(p["margin"]),
                "suggested_price": p["suggested_price"], "raise_by": p["raise_by"]}
    overdue = [r for r in snap["receivables"] if r["days"] >= OVERDUE_DAYS and r["name"] != ledger.UNKNOWN]
    if overdue:
        r = overdue[0]
        return {"type": "collect_baaki", "customer": r["name"], "amount": r["amount"], "days_pending": r["days"]}
    uncosted = [p for p in snap["products"] if p["unit_cost"] is None and p["units_sold"]]
    if uncosted:
        return {"type": "tell_making_cost", "product": max(uncosted, key=lambda p: p["income"])["name"]}
    return {"type": "keep_logging"}


def brief_facts(snap: dict) -> dict:
    today = date.fromisoformat(snap["today"])
    span = lambda a, b: ledger.totals(snap["txns"], (today - timedelta(days=a)).isoformat(),
                                      (today - timedelta(days=b)).isoformat())
    pick = lambda t: {k: t[k] for k in ("income", "expense", "surplus")}
    last7, prev7 = span(6, 0), span(13, 7)
    facts = {"today": pick(span(0, 0)), "last_7_days": pick(last7)}
    if prev7["income"] or prev7["expense"]:
        facts["previous_7_days"] = pick(prev7)
    sold = [p for p in snap["products"] if p["units_sold"]]
    if sold:
        best = max(sold, key=lambda p: p["income"])
        facts["best_seller"] = {"name": best["name"], "units_sold": best["units_sold"], "income": best["income"]}
    due = sum(r["amount"] for r in snap["receivables"])
    if due:
        facts["baaki_total"] = due
    facts["action"] = _action(snap)
    return facts


def brief_fallback(f: dict) -> str:
    w, a = f["last_7_days"], f["action"]
    s = f"గత 7 రోజుల్లో అమ్మకాలు ₹{inr(w['income'])}, ఖర్చులు ₹{inr(w['expense'])}, మిగులు ₹{inr(w['surplus'])}."
    if a["type"] == "raise_price" and "loss_per_unit" in a:
        s += (f" {a['product']} ఒక్కో దానిపై ₹{inr(a['loss_per_unit'])} నష్టం వస్తోంది. "
              f"ధర ₹{inr(a['raise_by'])} పెంచి ₹{inr(a['suggested_price'])} చేయండి.")
    elif a["type"] == "raise_price":
        s += (f" {a['product']} ఒక్కో దానిపై ₹{inr(a['margin_per_unit'])} మాత్రమే మిగులుతోంది. "
              f"ధర ₹{inr(a['suggested_price'])} చేస్తే బాగుంటుంది.")
    elif a["type"] == "collect_baaki":
        s += f" {a['customer']} గారి బాకీ ₹{inr(a['amount'])} {a['days_pending']} రోజులుగా ఉంది. గుర్తు చేయండి."
    elif a["type"] == "tell_making_cost":
        s += f" ఒక {a['product']} తయారీకి ఎంత ఖర్చవుతుందో చెప్తే, లాభం ఎంతో చెప్తాను."
    else:
        s += " రోజూ ఇలాగే పద్దు చెప్తూ ఉండండి."
    return s


def decision_fallback(f: dict) -> str:
    head = {"go": "{what} కోసం ముందుకు వెళ్ళవచ్చు.", "caution": "{what} విషయంలో జాగ్రత్తగా ఆలోచించండి.",
            "wait": "{what} కోసం ఇప్పుడే ఖర్చు పెట్టకుండా కొంత కాలం ఆగడం మంచిది."}[f["verdict"]]
    s = head.format(what=f["what"]) + f" ఖర్చు ₹{inr(f['cost'])}. మీకు నెలకు సుమారు ₹{inr(f['monthly_surplus_now'])} మిగులుతోంది."
    if "payback_months" in f:
        s += f" పెట్టిన డబ్బు సుమారు {f['payback_months']} నెలల్లో తిరిగి వస్తుంది."
    if "loan" in f:
        s += f" లోన్ తీసుకుంటే నెలకు కిస్తీ సుమారు ₹{inr(f['loan']['emi'])} అవుతుంది."
    return s + " చివరి నిర్ణయం మీదే."
