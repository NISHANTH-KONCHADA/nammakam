from app import ledger as L

TODAY = "2026-12-12"


def txn(kind, amount, date=TODAY, **more):
    return {"kind": kind, "amount": amount, "credit_amount": 0, "txn_date": date, "status": "confirmed",
            "source": "voice", **more}


def test_normalise_multiplies_in_code():
    t = L.normalise({"kind": "sale", "item": "బ్లౌజు", "quantity": 12, "unit_price": 250, "quote": "x"}, TODAY)
    assert (t["amount"], t["txn_date"], t["note"], t["evidence"]) == (3000, TODAY, None, "x")


def test_normalise_flags_a_total_that_disagrees_with_the_multiplication():
    t = L.normalise({"kind": "sale", "quantity": 12, "unit_price": 250, "amount": 2800}, TODAY)
    assert t["amount"] == 2800 and t["note"] == "mismatch:3000"


def test_normalise_derives_credit_from_part_payment():
    t = L.normalise({"kind": "sale", "amount": 700, "paid_amount": 300, "counterparty": "రమ"}, TODAY)
    assert t["credit_amount"] == 400


def test_normalise_rejects_unusable_items_and_future_dates():
    assert L.normalise({"kind": "gift", "amount": 5}, TODAY) is None
    assert L.normalise({"kind": "expense"}, TODAY) is None
    assert L.normalise({"kind": "expense", "amount": 50, "date": "2027-01-01"}, TODAY)["txn_date"] == TODAY
    assert L.normalise({"kind": "expense", "amount": 50, "date": "2026-12-11"}, TODAY)["txn_date"] == "2026-12-11"


def test_totals_separate_income_from_cash():
    txns = [txn("sale", 3000, credit_amount=400), txn("credit_given", 250), txn("payment_received", 150),
            txn("expense", 300), txn("asset_purchase", 1000)]
    assert L.totals(txns) == {"income": 3000, "expense": 300, "equipment": 1000, "cash_in": 2500,
                              "surplus": 2700, "net_cash": 1200}


def test_receivables_track_who_owes_and_since_when():
    txns = [txn("credit_given", 400, "2026-12-01", counterparty="సరోజ"),
            txn("payment_received", 400, "2026-12-03", counterparty="సరోజ"),
            txn("credit_given", 300, "2026-12-08", counterparty="సరోజ"),
            txn("sale", 700, "2026-12-10", credit_amount=700, counterparty="అనిత")]
    assert L.receivables(txns, TODAY) == [
        {"name": "అనిత", "amount": 700, "since": "2026-12-10", "days": 2},
        {"name": "సరోజ", "amount": 300, "since": "2026-12-08", "days": 4}]


def test_weekly_series_marks_the_unfinished_week():
    txns = [txn("sale", 700, "2026-12-01"), txn("expense", 200, "2026-12-09")]
    weeks = L.weekly_series(txns, TODAY)
    assert [(w["start"], w["surplus"], w["full"]) for w in weeks] == [
        ("2026-12-01", 700, True), ("2026-12-08", -200, False)]


def test_stats_scale_to_thirty_days_and_judge_history():
    txns = [txn("sale", 1000, "2026-12-03"), txn("expense", 400, "2026-12-12")]
    st = L.stats(txns, TODAY)
    assert (st["span_days"], st["monthly_income"], st["monthly_surplus"]) == (10, 3000, 1800)
    assert st["enough_history"] is False and L.stats([], TODAY)["entries"] == 0


def test_losing_product_gets_a_suggested_price():
    products = [{"name": "లైనింగ్ బ్లౌజు", "price": 250, "unit_cost": 254, "components": []},
                {"name": "సాదా బ్లౌజు", "price": 150, "unit_cost": 30, "components": []}]
    lined, plain = L.product_margins(products, [])
    assert (lined["margin"], lined["suggested_price"], lined["raise_by"]) == (-4, 300, 50)
    assert plain["margin"] == 120 and "suggested_price" not in plain


def test_emi_matches_the_standard_formula():
    assert L.emi(50_000, 12, 24) == 2354
    assert L.emi(12_000, 0, 12) == 1000


def _stats(surplus, enough=True, worst_week=None):
    return {"monthly_surplus": surplus, "span_days": 43, "enough_history": enough, "worst_week_surplus": worst_week}


def test_decision_verdicts():
    go = L.decision_test(22_000, 4000, 0, "loan", _stats(13_000, worst_week=2100), 1350)
    assert go["verdict"] == "go" and go["payback_months"] == 6 and go["baaki_pct_of_cost"] == 6
    assert L.decision_test(22_000, 4000, 0, "loan", _stats(13_000, enough=False), 0)["verdict"] == "caution"
    assert L.decision_test(22_000, 4000, 0, "loan", _stats(0), 0)["verdict"] == "wait"
    assert L.decision_test(22_000, 500, 800, "cash", _stats(13_000), 0)["flags"] == ["no_gain"]
    tight = L.decision_test(200_000, 9000, 0, "loan", _stats(13_000, worst_week=1000), 0)
    assert "emi_exceeds_worst_month" in tight["flags"] and tight["verdict"] != "go"
