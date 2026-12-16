"""Nammakam Passport: bank-facing documents assembled from the ledger, the profile and the scheme rules.

Numbers and eligibility come from code. Gemini only writes the English narrative (and transliterates
names), and that narrative must pass the number guard or a plain template is used instead.
"""
import hashlib
import json
import logging

from . import guard, insights, ledger, schemes, store
from .ai import gemini
from .nlu import STR, _obj

log = logging.getLogger("nammakam.passport")

SYSTEM = """You write a short, factual project report for a bank loan officer, in plain English, about a \
micro-enterprise whose owner keeps her accounts by voice notes. Use only FACTS. Never write a number that is not \
in FACTS. Write money as Rs. followed by the digits, for example Rs. 28,814. Do not exaggerate. Do not claim market size, demand or growth that FACTS do not support. Say plainly \
when the records are short. Never say the loan should be approved; the lender decides."""

TASK = """Write the report sections from FACTS as JSON.
- english: transliterate or translate these profile values from Telugu into English: name, business, town, \
district, loan_purpose. Leave a value empty if it is missing in FACTS.
- business_overview: who the owner is, what the business does, where, and for how long (2-3 sentences).
- products_and_customers: what she sells and at what prices, and what customers owe her if anything (2-3 sentences).
- purpose_of_loan: what the loan is for and how it helps the business, without promising results (2 sentences).
- repayment_capacity: average monthly income, expenses and surplus from her records, the estimated instalment and \
its share of the surplus, noting that the rate and tenure are illustrative assumptions (2-3 sentences)."""

SECTIONS = ["business_overview", "products_and_customers", "purpose_of_loan", "repayment_capacity"]
SCHEMA = _obj(["english", *SECTIONS],
              english=_obj(name=STR, business=STR, town=STR, district=STR, loan_purpose=STR),
              **{s: STR for s in SECTIONS})

STATES = {"telangana": "Telangana", "andhra_pradesh": "Andhra Pradesh", "other": "Other"}
CHECKLIST = ["Aadhaar card", "PAN card", "Bank passbook or statement (last 6 months)", "Two passport-size photos",
             "Proof of business address", "Quotation for the machine or equipment to be bought",
             "Udyam certificate, if registered", "SHG membership details, if a member"]
DISCLAIMERS = [
    "Figures come from the owner's own voice and photo records captured by Nammakam. They are self-reported and "
    "have not been audited.",
    "This document is not a credit score, a loan approval or a guarantee. The lender decides.",
    "The interest rate and tenure behind the instalment estimate are illustrative assumptions.",
    f"Scheme rules were checked against the cited official sources on {schemes.VERIFIED_ON} and may have changed.",
]


def _facts(p: dict, snap: dict, loan: dict | None) -> dict:
    st = snap["stats"]
    facts = {"owner": p.get("name"), "business": p.get("business"), "town": p.get("town"),
             "district": p.get("district"), "state": STATES.get(p.get("state")), "runs_from": p.get("place"),
             "years_in_business": p.get("years_in_business"), "shg_member": p.get("shg_member"),
             "records": {"days_covered": st["span_days"], "days_with_entries": st["days_logged"],
                         "entries": st["entries"], "owner_confirmed_pct": st["confirmed_pct"]},
             "monthly_average": {"income": st["monthly_income"], "expense": st["monthly_expense"],
                                 "surplus": st["monthly_surplus"]},
             "products": [{"name": x["name"], "price": x["price"], "units_sold": x["units_sold"]}
                          for x in sorted(snap["products"], key=lambda x: -x["income"])[:4]],
             "dues_from_customers": sum(r["amount"] for r in snap["receivables"])}
    if loan:
        facts["loan"] = {**{k: loan[k] for k in ("amount", "emi", "months", "rate_pct_assumed",
                                                 "emi_pct_of_surplus", "surplus_cover")},
                         "purpose": p.get("loan_purpose")}
    return facts


def _template_narrative(f: dict) -> dict:
    m, r = f["monthly_average"], f["records"]
    out = {"english": {}, "generated_by": "template",
           "business_overview": f"{f['owner']} runs a {f['business']} business in {f['town']}, "
                                f"and has done so for about {f['years_in_business']} years.",
           "products_and_customers": "Main products: " + ", ".join(
               f"{x['name']} (₹{x['price']})" for x in f["products"] if x["price"]) + ". "
               f"Customers currently owe ₹{f['dues_from_customers']}.",
           "purpose_of_loan": "", "repayment_capacity":
               f"Over {r['days_covered']} days of records, average monthly income is ₹{m['income']}, expenses "
               f"₹{m['expense']} and surplus ₹{m['surplus']}."}
    if "loan" in f:
        lo = f["loan"]
        out["purpose_of_loan"] = f"A loan of ₹{lo['amount']} is requested for: {lo['purpose']}."
        out["repayment_capacity"] += (f" At an assumed {lo['rate_pct_assumed']}% a year over {lo['months']} months, "
                                      f"the instalment would be about ₹{lo['emi']} a month.")
    return out


def _narrative(user_id: str, facts: dict) -> dict:
    """Generate the narrative once per distinct set of facts; reuse the cached copy otherwise."""
    key = hashlib.sha256(json.dumps(facts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    cached = store.get_document(user_id, "narrative")
    if cached and cached.get("key") == key:
        return cached["body"]
    body = _template_narrative(facts)
    prompt = f"{TASK}\n\nFACTS (JSON):\n{json.dumps(facts, ensure_ascii=False)}"
    for _ in range(2):
        try:
            out = gemini.generate_json(prompt, SCHEMA, system=SYSTEM, temperature=0.3)
        except gemini.AIError as e:
            log.warning("narrative failed: %s", e)
            break
        bad = guard.unsupported(" ".join(out.get(s, "") for s in SECTIONS), facts)
        if not bad:
            body = {**out, "generated_by": "gemini"}
            break
        prompt += f"\n\nYour draft used numbers that are not in FACTS: {bad}. Rewrite using only FACTS."
    store.log_event(user_id, "narrative_" + body["generated_by"])
    if body["generated_by"] == "gemini":  # a template result is not cached, so the model is tried again next time
        store.save_document(user_id, "narrative", {"key": key, "body": body})
    return body


def _udyam_draft(p: dict, en: dict, snap: dict) -> list[dict]:
    """Field sheet for the Udyam form. Identity and bank numbers are never collected by Nammakam."""
    at_centre = "To be entered by the owner at the centre. Nammakam does not collect this."
    year = int(snap["today"][:4]) - int(p.get("years_in_business") or 0)
    place = ", ".join(x for x in (en.get("town") or p.get("town"), en.get("district") or p.get("district"),
                                  STATES.get(p.get("state"))) if x)
    row = lambda label, value, note=None: {"label": label, "value": value, "note": note}
    return [
        row("Aadhaar number", None, at_centre),
        row("Name of entrepreneur", en.get("name") or p.get("name"), "Must match the name on Aadhaar"),
        row("PAN", None, at_centre),
        row("Type of organisation", "Proprietorship"),
        row("Name of enterprise", None, "The owner chooses a name for the business"),
        row("Location of unit", place),
        row("Year of starting the business", str(year) if p.get("years_in_business") else None, "Approximate"),
        row("Activity", en.get("business") or p.get("business"),
            "Choose the matching NIC code using the search on the Udyam portal"),
        row("Persons employed", None, "Count the owner and any helpers"),
        row("Investment in machines and equipment", snap["totals"]["equipment"] or None,
            "Only purchases recorded in Nammakam; add the value of machines already owned"),
        row("Turnover (yearly estimate)", snap["stats"]["monthly_income"] * 12,
            f"Average monthly income from {snap['stats']['span_days']} days of records, times 12"),
        row("Bank account and IFSC", None, at_centre),
    ]


def build(user_id: str, narrative: bool = True) -> dict:
    """Assemble the full Passport. `narrative=False` skips the model-written report (a template is used)."""
    p, snap = store.get_user(user_id)["profile"], insights.snapshot(user_id)
    st = snap["stats"]
    loan = ledger.repayment(p["loan_amount"], st) if p.get("loan_amount") else None
    facts = _facts(p, snap, loan)
    narrative = _narrative(user_id, facts) if narrative else _template_narrative(facts)
    en = narrative.get("english") or {}
    if loan:
        loan["purpose"] = en.get("loan_purpose") or p.get("loan_purpose")
    return {
        "generated_on": snap["today"],
        "owner": {"name": p.get("name"), "name_en": en.get("name"), "business": p.get("business"),
                  "business_en": en.get("business"), "town": p.get("town"), "town_en": en.get("town"),
                  "district_en": en.get("district") or p.get("district"), "state": STATES.get(p.get("state")),
                  "area_type": p.get("area_type"), "place": p.get("place"),
                  "years_in_business": p.get("years_in_business"), "shg_member": p.get("shg_member")},
        "record_strength": {k: st[k] for k in ("entries", "first_date", "span_days", "days_logged",
                                               "confirmed_pct", "sources", "enough_history")},
        "cashflow": {"weeks": snap["weeks"], "totals": snap["totals"],
                     "monthly": {k: st[f"monthly_{k}"] for k in ("income", "expense", "surplus")}},
        "receivables": {"total": sum(r["amount"] for r in snap["receivables"]), "count": len(snap["receivables"])},
        "products": snap["products"],
        "loan": loan,
        "narrative": narrative,
        "schemes": schemes.match(p),
        "udyam_draft": _udyam_draft(p, en, snap),
        "checklist": CHECKLIST,
        "disclaimers": DISCLAIMERS,
    }


READY_TASK = """Her Nammakam Passport (her loan papers) is ready. Tell her so, warmly. Say how many days of records \
it is based on, her average monthly income and what is left each month (surplus). If FACTS.loan is present, say \
the estimated monthly instalment for the loan she wants and that this is only an estimate. If records_are_short \
is true, say a few more weeks of daily records will make it stronger. Tell her she can show it at the bank or to \
a Bank Sakhi, and that the bank decides on the loan."""


def ready_facts(doc: dict) -> dict:
    facts = {"days_of_records": doc["record_strength"]["span_days"],
             "monthly_income": doc["cashflow"]["monthly"]["income"],
             "monthly_surplus": doc["cashflow"]["monthly"]["surplus"],
             "records_are_short": not doc["record_strength"]["enough_history"]}
    if doc["loan"]:
        facts["loan"] = {"amount": doc["loan"]["amount"], "estimated_instalment": doc["loan"]["emi"]}
    return facts
