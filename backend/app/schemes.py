"""Government-scheme eligibility as explicit rules. No AI decides eligibility.

Every rule below was checked against the cited official page on VERIFIED_ON. Scheme rules change:
re-verify before relying on them. The engine reports what it could not confirm instead of guessing.
"""
VERIFIED_ON = "2026-12-12"

ELIGIBLE, CHECK, NOT_ELIGIBLE, DONE = "eligible", "check", "not_eligible", "done"
_ORDER = {ELIGIBLE: 0, CHECK: 1, DONE: 2, NOT_ELIGIBLE: 3}

# The 18 trades listed on pmvishwakarma.gov.in, mapped to the trade keys used in profiles.
VISHWAKARMA_TRADES = {"tailor", "barber", "washerman", "cobbler", "potter", "carpenter", "goldsmith", "blacksmith",
                      "garland_maker", "basket_maker", "toy_maker", "mason", "boat_maker", "armourer", "locksmith",
                      "sculptor", "toolkit_maker", "fishing_net_maker"}

SCHEMES = {
    "mudra": {
        "name": "Pradhan Mantri MUDRA Yojana (PMMY)", "name_te": "ప్రధాన మంత్రి ముద్ర యోజన", "kind": "loan",
        "summary": "Collateral-free loans for non-farm, income-generating micro enterprises in manufacturing, "
                   "trading and services. Shishu: up to ₹50,000. Kishore: above ₹50,000 up to ₹5 lakh. "
                   "Tarun: above ₹5 lakh up to ₹10 lakh. Tarun Plus: above ₹10 lakh up to ₹20 lakh, only for "
                   "borrowers who repaid a Tarun loan.",
        "apply": "At a bank, regional rural bank, small finance bank, NBFC or microfinance institution.",
        "source": {"title": "Department of Financial Services, Ministry of Finance",
                   "url": "https://financialservices.gov.in/pradhan-mantri-mudra-yojana-pmmy"}},
    "pm_vishwakarma": {
        "name": "PM Vishwakarma", "name_te": "పీఎం విశ్వకర్మ", "kind": "loan",
        "summary": "For artisans in 18 traditional trades (tailor included). Collateral-free loans of up to "
                   "₹1 lakh (18 months) and then up to ₹2 lakh (30 months) at 5% interest, a toolkit incentive "
                   "of up to ₹15,000, and skill training with a ₹500-a-day stipend.",
        "apply": "Register through a Common Service Centre (CSC) or pmvishwakarma.gov.in.",
        "source": {"title": "PM Vishwakarma portal, Ministry of MSME", "url": "https://pmvishwakarma.gov.in/"}},
    "pm_svanidhi": {
        "name": "PM SVANidhi", "name_te": "పీఎం స్వనిధి", "kind": "loan",
        "summary": "Collateral-free working-capital loans for street vendors in three tranches: up to ₹15,000 "
                   "(12 months), ₹25,000 (18 months) and ₹50,000 (36 months), each after repaying the previous "
                   "one, with a 7% interest subsidy. Lending period runs until 31 March 2030.",
        "apply": "On the PM SVANidhi portal or mobile app, or with help from the Urban Local Body.",
        "source": {"title": "PM SVANidhi portal, Ministry of Housing and Urban Affairs",
                   "url": "https://pmsvanidhi.mohua.gov.in/"}},
    "stree_nidhi": {
        "name": "Stree Nidhi", "name_te": "స్త్రీ నిధి", "kind": "loan",
        "summary": "State-promoted credit cooperative in Telangana and Andhra Pradesh that lends to women "
                   "self-help-group (SHG) members through their SHG and Village Organisation. Official district "
                   "pages describe loans from ₹40,000 up to ₹3 lakh at 11% a year, disbursed within 48 hours.",
        "apply": "Through your SHG and Village Organisation (VO).",
        "source": {"title": "Stree Nidhi Credit Cooperative Federation",
                   "url": "https://streenidhi.telangana.gov.in/SNTG/UI/Home.aspx"},
        "source_ap": {"title": "Stree Nidhi Andhra Pradesh",
                      "url": "https://www.sthreenidhi.ap.gov.in/SNBank/UI/Home.aspx"}},
    "pmegp": {
        "name": "Prime Minister's Employment Generation Programme (PMEGP)", "name_te": "పీఎంఈజీపీ", "kind": "loan",
        "summary": "Credit-linked subsidy for setting up NEW micro enterprises. Project cost up to ₹50 lakh "
                   "(manufacturing) or ₹20 lakh (service). Subsidy 15% urban / 25% rural for the general "
                   "category and 25% urban / 35% rural for the special category (women included); own "
                   "contribution 10% general, 5% special.",
        "apply": "Online on the KVIC PMEGP e-portal; implemented through KVIC, KVIB, District Industries "
                 "Centres and banks.",
        "source": {"title": "KVIC PMEGP e-portal FAQ",
                   "url": "https://www.kviconline.gov.in/pmegpeportal/jsp/FAQ.jsp"}},
    "udyam": {
        "name": "Udyam Registration", "name_te": "ఉద్యమ్ రిజిస్ట్రేషన్", "kind": "registration",
        "summary": "Free, paperless, permanent MSME registration based on self-declaration. A micro enterprise "
                   "has investment up to ₹2.5 crore and turnover up to ₹10 crore. It is recognition, not a "
                   "loan, but banks and schemes commonly ask for it.",
        "apply": "Online at udyamregistration.gov.in (free). Informal micro enterprises without PAN or GST "
                 "can be registered through the Udyam Assist Platform by a bank or lender.",
        "source": {"title": "Udyam Registration portal, Ministry of MSME",
                   "url": "https://udyamregistration.gov.in/"}},
}

# Profile fields the rules read, in the order the assistant asks for them.
REQUIRED_FIELDS = ["name", "business", "town", "state", "area_type", "gender", "place", "years_in_business",
                   "shg_member", "prior_loan", "loan_amount", "loan_purpose", "has_udyam"]


def _result(status: str, headline: str, reasons: list[str], to_confirm: list[str] | None = None,
            missing: list[str] | None = None, next_step: str | None = None) -> dict:
    return {"status": status, "headline": headline, "reasons": reasons, "to_confirm": to_confirm or [],
            "missing": missing or [], "next_step": next_step}


def _mudra(p: dict) -> dict:
    amount = p.get("loan_amount")
    confirm = ["Applicant is not a loan defaulter", "The lender sets the interest rate and decides on sanction"]
    if not amount:
        return _result(CHECK, "Collateral-free loans up to ₹20 lakh", ["Loan amount not yet known"], confirm,
                       ["loan_amount"])
    if amount > 2_000_000:
        return _result(NOT_ELIGIBLE, "Maximum loan is ₹20 lakh", ["Loan need is above the ₹20 lakh ceiling"])
    if amount > 1_000_000:
        return _result(CHECK, "Tarun Plus: above ₹10 lakh up to ₹20 lakh",
                       ["Tarun Plus is only for borrowers who availed and repaid a Tarun loan"], confirm)
    category, limit = (("Shishu", "up to ₹50,000") if amount <= 50_000 else
                       ("Kishore", "above ₹50,000 up to ₹5 lakh") if amount <= 500_000 else
                       ("Tarun", "above ₹5 lakh up to ₹10 lakh"))
    return _result(ELIGIBLE, f"{category}: {limit}",
                   ["Non-farm, income-generating micro enterprise",
                    f"Loan need falls in the {category} category ({limit})"], confirm)


def _vishwakarma(p: dict) -> dict:
    head = "Up to ₹1 lakh at 5% interest, plus toolkit incentive up to ₹15,000"
    trade, prior, years = p.get("trade"), p.get("prior_loan"), p.get("years_in_business")
    if not trade:
        return _result(CHECK, head, ["Trade not yet known"], missing=["business"])
    if trade not in VISHWAKARMA_TRADES:
        return _result(NOT_ELIGIBLE, head, ["Trade is not among the 18 trades covered by the scheme"])
    if years == 0:
        return _result(NOT_ELIGIBLE, head, ["Applicant must already be working in the trade when registering"])
    if prior == "active":
        return _result(NOT_ELIGIBLE, head, ["An outstanding loan under a similar scheme (MUDRA, PM SVANidhi, "
                                            "PMEGP) rules out registration until it is repaid"])
    confirm = ["Only one member of a family can register", "No family member is in government service",
               "The first loan tranche is released after basic training (5 to 7 days)"]
    reasons = ["Trade is one of the 18 covered trades", "Self-employed and working in the trade"]
    if prior == "repaid":
        reasons.append("Earlier scheme loan is fully repaid")
        confirm.append("The earlier loan was MUDRA or PM SVANidhi (a PMEGP loan in the last 5 years is not allowed)")
    if (p.get("loan_amount") or 0) > 100_000:
        reasons.append("First tranche is capped at ₹1 lakh; a second tranche of up to ₹2 lakh can follow")
    if prior is None:
        return _result(CHECK, head, reasons + ["Earlier scheme loans not yet known"], confirm, ["prior_loan"])
    return _result(ELIGIBLE, head, reasons, confirm)


def _svanidhi(p: dict) -> dict:
    head = "First tranche up to ₹15,000 for 12 months, with 7% interest subsidy"
    place = p.get("place")
    if not place:
        return _result(CHECK, head, ["Place of business not yet known"], missing=["place"])
    if place != "street":
        return _result(NOT_ELIGIBLE, head, ["The scheme is for street vendors and hawkers only"])
    confirm = ["Certificate of Vending, vendor ID card, or Letter of Recommendation from the Urban Local Body"]
    if p.get("area_type") == "rural":
        return _result(CHECK, head, ["Street vendor", "Coverage is urban, and is being extended in stages to "
                                     "census towns and peri-urban areas: confirm that your town is covered"], confirm)
    return _result(ELIGIBLE, head, ["Street vendor in an urban area"], confirm)


def _stree_nidhi(p: dict) -> dict:
    head = "Up to ₹3 lakh through your SHG, at 11% a year"
    state, member = p.get("state"), p.get("shg_member")
    if not state:
        return _result(CHECK, head, ["State not yet known"], missing=["state"])
    if state not in ("telangana", "andhra_pradesh"):
        return _result(NOT_ELIGIBLE, head, ["Stree Nidhi operates in Telangana and Andhra Pradesh only"])
    if p.get("gender") == "male":
        return _result(NOT_ELIGIBLE, head, ["Stree Nidhi lends to women SHG members"])
    if member is None:
        return _result(CHECK, head, ["SHG membership not yet known"], missing=["shg_member"])
    if member == "no":
        return _result(NOT_ELIGIBLE, head, ["Only SHG members can borrow"],
                       next_step="Joining a self-help group through SERP (rural) or MEPMA (urban) opens this route")
    return _result(ELIGIBLE, head, ["Woman SHG member in " + state.replace("_", " ").title()],
                   ["The loan limit depends on the grading of your SHG and Village Organisation",
                    "The loan is requested through the SHG and Village Organisation"])


def _pmegp(p: dict) -> dict:
    years, female, area = p.get("years_in_business"), p.get("gender") == "female", p.get("area_type")
    head = "Subsidy of 15% to 35% of project cost for a new unit"
    if years is None:
        return _result(CHECK, head, ["Not yet known whether the business has started"], missing=["years_in_business"])
    if years > 0:
        if p.get("prior_loan") in ("active", "repaid"):
            return _result(CHECK, head, ["PMEGP funds new units; a second-loan component exists only for upgrading "
                                         "well-run units already financed under PMEGP or MUDRA"])
        return _result(NOT_ELIGIBLE, head, ["PMEGP funds new units only; an existing business does not qualify"])
    rates = {"rural": 35 if female else 25, "urban": 25 if female else 15}
    share = 5 if female else 10
    rate = f"{rates[area]}%" if area in rates else f"{rates['urban']}% (urban) or {rates['rural']}% (rural)"
    reasons = ["New unit: the business has not started yet"]
    reasons.append("Women are in the special category" if female else
                   "General category, unless the applicant belongs to a special category "
                   "(SC, ST, OBC, minority, ex-serviceman, person with disability)")
    return _result(ELIGIBLE, f"Subsidy {rate} of project cost; own contribution {share}%", reasons,
                   ["Project cost within ₹50 lakh (manufacturing) or ₹20 lakh (service)",
                    "No subsidy already received under another government scheme",
                    "The subsidy is back-ended: it is adjusted against the loan later, not paid upfront"])


def _udyam(p: dict) -> dict:
    if p.get("has_udyam") == "yes":
        return _result(DONE, "Already registered", ["Udyam registration is permanent and needs no renewal"])
    return _result(ELIGIBLE, "Free, online, permanent MSME registration",
                   ["Micro enterprise: investment up to ₹2.5 crore and turnover up to ₹10 crore"],
                   ["Aadhaar number of the proprietor",
                    "PAN is required; without PAN or GST, a bank or lender can register the business through the "
                    "Udyam Assist Platform"])


_RULES = {"mudra": _mudra, "pm_vishwakarma": _vishwakarma, "pm_svanidhi": _svanidhi, "stree_nidhi": _stree_nidhi,
          "pmegp": _pmegp, "udyam": _udyam}


def match(profile: dict) -> list[dict]:
    """Evaluate every scheme against the profile; eligible ones first."""
    out = []
    for sid, rule in _RULES.items():
        meta = SCHEMES[sid]
        source = meta["source_ap"] if sid == "stree_nidhi" and profile.get("state") == "andhra_pradesh" \
            else meta["source"]
        out.append({"id": sid, "name": meta["name"], "name_te": meta["name_te"], "kind": meta["kind"],
                    "summary": meta["summary"], "apply": meta["apply"], "source": source,
                    "verified_on": VERIFIED_ON, **rule(profile)})
    return sorted(out, key=lambda s: _ORDER[s["status"]])


def missing_fields(profile: dict) -> list[str]:
    """Profile questions still to ask, skipping ones that cannot change any result."""
    skip = set()
    if profile.get("gender") == "male" or profile.get("state") == "other":
        skip.add("shg_member")
    return [f for f in REQUIRED_FIELDS if profile.get(f) is None and f not in skip]
