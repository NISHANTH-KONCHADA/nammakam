"""Reproducible accuracy check of the understanding step against the live model.

Run:  python -m tests.eval_extraction          (from backend/, needs GEMINI_API_KEY)
The sentences are held out: none of them appears as an example in the prompts.
"""
import os
import sys
import time

from app import ledger, nlu

sys.stdout.reconfigure(encoding="utf-8")
TODAY, YESTERDAY, DAY_BEFORE = "2026-12-12", "2026-12-11", "2026-12-10"
PAUSE = float(os.getenv("EVAL_PAUSE", "6"))  # seconds between cases, to stay under free-tier rate limits
CTX = {"today": TODAY, "products": ["సాదా బ్లౌజు", "లైనింగ్ బ్లౌజు", "చుడీదార్"], "customers": ["సరోజ", "పద్మ"]}


def txn(kind, amount, **more):
    return {"kind": kind, "amount": amount, **more}


# (message, expected intent, expected transactions after code normalisation)
LOG_CASES = [
    ("ఈ రోజు మూడు చుడీదార్లు కుట్టాను, ఒక్కొక్కటి 350", [txn("sale", 1050, quantity=3, item="చుడీదార్")]),
    ("నిన్న 40 ప్లేట్ల దోశ అమ్మాను, ప్లేట్ 30 రూపాయలు. గ్యాస్ సిలిండర్ 950 కి తెచ్చాను",
     [txn("sale", 1200, quantity=40, txn_date=YESTERDAY), txn("expense", 950)]),
    ("లత 600 బాకీ పెట్టింది", [txn("credit_given", 600, counterparty="లత")]),
    ("సరోజ గారు పాత బాకీ 400 ఇచ్చారు", [txn("payment_received", 400, counterparty="సరోజ")]),
    ("షాపు అద్దె రెండు వేల ఐదు వందలు కట్టాను", [txn("expense", 2500, category="rent")]),
    ("పద్మకి నాలుగు బ్లౌజులు ఇచ్చాను ఆరు వందలు, రెండు వందలు ఇచ్చింది మిగతాది రేపు ఇస్తుంది",
     [txn("sale", 600, credit_amount=400, counterparty="పద్మ")]),
    ("కొత్త ఐరన్ బాక్స్ 1800 కి కొన్నాను", [txn("asset_purchase", 1800)]),
    ("ఈ రోజు పాలు 60 లీటర్లు అమ్మాను లీటరు 55, దాణా 1200 కి కొన్నాను", [txn("sale", 3300), txn("expense", 1200)]),
    ("హెల్పర్ కి వారం కూలీ 1500 ఇచ్చాను", [txn("expense", 1500, category="wages")]),
    ("మొన్న 10 సాదా బ్లౌజులు ఇచ్చాను ఒక్కొక్కటి 150",
     [txn("sale", 1500, item="సాదా బ్లౌజు", txn_date=DAY_BEFORE)]),
]
ROUTE_CASES = [
    ("ఈ వారం ఎంత మిగిలింది?", "summary"), ("ఎంబ్రాయిడరీ మిషన్ కొనమంటావా? 35 వేలు", "decision"),
    ("నాకు ముద్ర లోన్ కావాలి, కాగితాలు తయారు చేయి", "passport"),
    ("ప్రభుత్వం నుంచి నాకేమైనా సబ్సిడీ వస్తుందా?", "schemes"),
    ("బ్యాంక్ మేనేజర్ తో మాట్లాడటం ప్రాక్టీస్ చేద్దాం", "rehearsal"),
    ("ఇంతకు ముందు లోన్ తీసుకున్న ఎవరినైనా పరిచయం చేయి", "akka"), ("బాకీ ఉన్నవాళ్ళకి గుర్తు చేయాలి", "baaki"),
    ("అవును సరైనదే", "yes"), ("కాదు తప్పు", "no"), ("నమస్కారం", "help"),
    ("కొత్త కస్టమర్లు రావాలంటే ఏం చేయాలి?", "advice"), ("చివరిది తీసేయ్, తప్పుగా చెప్పాను", "undo"),
]
FIELD_CASES = [
    ("product_cost", "ఒక సాదా బ్లౌజుకి దారం 15, హుక్స్ 10, కరెంటు 5 అవుతుంది, 150 కి కుడతాను", None,
     lambda r: r.get("product") == "సాదా బ్లౌజు" and r.get("price") == 150
     and sorted(c["cost"] for c in r["components"]) == [5, 10, 15]),
    ("decision", "లోన్ తీసుకుని 60 వేలతో పిండి మిషన్ పెడితే నెలకు 8 వేలు వస్తుంది, పెట్టనా?", None,
     lambda r: r.get("cost") == 60000 and r.get("extra_monthly_income") == 8000 and r.get("funding") == "loan"),
    ("profile", "నా పేరు రాధ, తెనాలిలో షాపులో బ్యూటీ పార్లర్ నడుపుతున్నాను, రెండేళ్ళ నుంచి", None,
     lambda r: r.get("name") == "రాధ" and r.get("trade") == "beauty" and r.get("place") == "shop"
     and r.get("years_in_business") == 2 and r.get("state") == "andhra_pradesh"),
    ("profile", "డెబ్బై ఐదు వేలు", "మీకు ఎంత లోన్ కావాలి?", lambda r: 75000 in (r.get("loan_amount"), r.get("number"))),
    ("profile", "ముద్ర లోన్ తీసుకున్నాను, మొత్తం కట్టేశాను",
     "ఇంతకు ముందు ముద్ర, స్వనిధి లాంటి ప్రభుత్వ పథకం కింద లోన్ తీసుకున్నారా?",
     lambda r: r.get("prior_loan") == "repaid"),
]


def _txns_match(got: list[dict], want: list[dict]) -> bool:
    got = [g for g in (ledger.normalise(t, TODAY) for t in got) if g]
    return len(got) == len(want) and all(all(g.get(k) == v for k, v in w.items()) for g, w in zip(got, want))


def main() -> None:
    results, t0 = [], time.time()
    for text, want in LOG_CASES:
        r = nlu.understand(text, CTX)
        ok = r["intent"] == "log" and _txns_match(r.get("transactions", []), want)
        results.append(("log", text, ok, r))
        time.sleep(PAUSE)
    for text, want in ROUTE_CASES:
        r = nlu.route(text, CTX)
        results.append(("route", text, r["intent"] == want, r))
        time.sleep(PAUSE)
    for task, text, asked, check in FIELD_CASES:
        ctx = {**CTX, "awaiting": asked}
        r = nlu.decision(text) if task == "decision" else getattr(nlu, task)(text, ctx)
        results.append((task, text, bool(check(r)), r))
        time.sleep(PAUSE)
    for task, text, ok, r in results:
        print(f"{'PASS' if ok else 'FAIL'}  [{task}] {text}" + ("" if ok else f"\n      got: {r}"))
    passed = sum(ok for _, _, ok, _ in results)
    print(f"\n{passed}/{len(results)} cases passed ({100 * passed / len(results):.0f}%) in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
