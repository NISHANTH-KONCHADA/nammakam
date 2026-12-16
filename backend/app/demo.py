"""Sample data for demonstrations: six weeks of records for 'Lakshmi', a home tailor in Siddipet.

Everything here is invented and is stored with source='demo' so it is never mistaken for real records.
"""
import random
from datetime import date, timedelta

from . import store

PROFILE = {"name": "లక్ష్మి", "business": "టైలరింగ్", "trade": "tailor", "town": "సిద్దిపేట", "district": "సిద్దిపేట",
           "state": "telangana", "area_type": "urban", "gender": "female", "place": "home", "years_in_business": 6,
           "shg_member": "yes", "prior_loan": "none", "loan_amount": 50000,
           "loan_purpose": "రెండో కుట్టు మిషన్, ఓవర్‌లాక్ మిషన్ కొనడానికి", "has_udyam": "no"}

# name, price, (lowest, highest) units a day, making-cost components as (name, expense category, cost per unit)
PRODUCTS = [
    ("సాదా బ్లౌజు", 150, (2, 5), [("దారం, హుక్స్", "material", 25), ("కరెంటు", None, 5)]),
    ("లైనింగ్ బ్లౌజు", 250, (1, 2), [("లైనింగ్ గుడ్డ", "material", 110), ("దారం, హుక్స్", "material", 24),
                                    ("హెల్పర్ కూలీ", "wages", 120)]),
    ("చుడీదార్", 350, (0, 1), [("దారం, హుక్స్", "material", 40), ("కాన్వాస్", "material", 35),
                              ("హెల్పర్ కూలీ", "wages", 60)]),
    ("ఫాల్ పీకో", 60, (1, 3), [("ఫాల్ క్లాత్", "material", 20), ("దారం, హుక్స్", "material", 5)]),
]
# (days ago, customer, amount): dues that are still unpaid, and dues that were paid back later
CREDIT = [(27, "సరోజ", 400), (20, "పద్మ", 300), (9, "అనిత", 700), (3, "రమ", 250)]
REPAID = [(12, "పద్మ", 300)]
DAYS = 42


def seed(user_id: str) -> None:
    """Replace the user's profile and add the sample ledger, ending yesterday."""
    rng, today = random.Random(27), date.fromisoformat(store.today())
    txns, week_costs = [], {}

    def flush(day: date) -> None:
        for (name, category), amount in week_costs.items():
            txns.append({"kind": "expense", "item": name, "amount": amount, "category": category,
                         "txn_date": day.isoformat()})
        week_costs.clear()

    for ago in range(DAYS, 0, -1):
        day = today - timedelta(days=ago)
        if day.weekday() == 6:  # Sunday: closed
            continue
        for name, price, (low, high), parts in PRODUCTS:
            units = rng.randint(low, high)
            if not units:
                continue
            txns.append({"kind": "sale", "item": name, "quantity": units, "unit_price": price,
                         "amount": units * price, "txn_date": day.isoformat()})
            for part, category, cost in parts:
                if category:
                    week_costs[(part, category)] = week_costs.get((part, category), 0) + units * cost
        if day.weekday() in (2, 5):  # materials are bought and the helper is paid on Wednesdays and Saturdays
            flush(day)
        if day.day == 5:
            txns.append({"kind": "expense", "item": "కరెంటు బిల్లు", "amount": 600, "category": "utilities",
                         "txn_date": day.isoformat()})
    flush(today - timedelta(days=1))
    txns.append({"kind": "expense", "item": "మిషన్ రిపేర్", "amount": 350, "category": "other",
                 "txn_date": (today - timedelta(days=17)).isoformat()})
    for ago, who, amount in CREDIT:
        txns.append({"kind": "credit_given", "amount": amount, "counterparty": who,
                     "txn_date": (today - timedelta(days=ago)).isoformat()})
    for ago, who, amount in REPAID:
        txns.append({"kind": "payment_received", "amount": amount, "counterparty": who,
                     "txn_date": (today - timedelta(days=ago)).isoformat()})

    store.save_profile(user_id, dict(PROFILE))
    store.add_transactions(user_id, txns, source="demo", status="confirmed")
    for name, price, _, parts in PRODUCTS:
        store.upsert_product(user_id, name, price=price, unit_cost=sum(c for _, _, c in parts),
                             components=[{"name": n, "cost": c} for n, _, c in parts])
