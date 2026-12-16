from app import guard, schemes
from app.demo import PROFILE as LAKSHMI


def status(profile: dict) -> dict:
    return {s["id"]: s for s in schemes.match(profile)}


def test_existing_woman_tailor_in_an_shg():
    s = status(LAKSHMI)
    assert s["mudra"]["status"] == "eligible" and s["mudra"]["headline"].startswith("Shishu")
    assert s["pm_vishwakarma"]["status"] == "eligible"
    assert s["stree_nidhi"]["status"] == "eligible"
    assert s["pmegp"]["status"] == "not_eligible"        # new units only
    assert s["pm_svanidhi"]["status"] == "not_eligible"  # works from home, not a street vendor
    assert s["udyam"]["status"] == "eligible"
    assert all(x["source"]["url"].startswith("https://") and x["verified_on"] for x in s.values())


def test_mudra_category_follows_the_loan_amount():
    for amount, category in [(50_000, "Shishu"), (50_001, "Kishore"), (500_000, "Kishore"), (800_000, "Tarun")]:
        assert status({**LAKSHMI, "loan_amount": amount})["mudra"]["headline"].startswith(category)
    assert status({**LAKSHMI, "loan_amount": 1_500_000})["mudra"]["status"] == "check"
    assert status({**LAKSHMI, "loan_amount": 2_500_000})["mudra"]["status"] == "not_eligible"


def test_outstanding_scheme_loan_blocks_vishwakarma_but_a_repaid_one_does_not():
    assert status({**LAKSHMI, "prior_loan": "active"})["pm_vishwakarma"]["status"] == "not_eligible"
    assert status({**LAKSHMI, "prior_loan": "repaid"})["pm_vishwakarma"]["status"] == "eligible"
    assert status({**LAKSHMI, "trade": "beauty"})["pm_vishwakarma"]["status"] == "not_eligible"


def test_new_rural_woman_founder_gets_the_special_pmegp_rate():
    s = status({"gender": "female", "area_type": "rural", "years_in_business": 0, "place": "home"})
    assert s["pmegp"]["status"] == "eligible"
    assert "35%" in s["pmegp"]["headline"] and "5%" in s["pmegp"]["headline"]
    man = status({"gender": "male", "area_type": "urban", "years_in_business": 0})["pmegp"]
    assert "15%" in man["headline"] and "10%" in man["headline"]


def test_stree_nidhi_and_svanidhi_conditions():
    assert status({**LAKSHMI, "shg_member": "no"})["stree_nidhi"]["next_step"]
    assert status({**LAKSHMI, "gender": "male"})["stree_nidhi"]["status"] == "not_eligible"
    assert status({**LAKSHMI, "state": "other"})["stree_nidhi"]["status"] == "not_eligible"
    assert status({**LAKSHMI, "place": "street"})["pm_svanidhi"]["status"] == "eligible"
    assert status({**LAKSHMI, "place": "street", "area_type": "rural"})["pm_svanidhi"]["status"] == "check"


def test_unknown_answers_are_reported_not_guessed():
    s = status({})
    assert {x["status"] for x in s.values()} <= {"check", "eligible"}
    assert s["mudra"]["missing"] == ["loan_amount"] and s["stree_nidhi"]["missing"] == ["state"]


def test_missing_fields_skip_questions_that_cannot_matter():
    assert schemes.missing_fields(LAKSHMI) == []
    assert schemes.missing_fields({})[:3] == ["name", "business", "town"]
    assert "shg_member" not in schemes.missing_fields({"gender": "male"})
    assert schemes.missing_fields({**LAKSHMI, "years_in_business": 0}) == []  # zero is an answer


FACTS = {"income": 3000, "loan": {"emi": 2354, "months": 24}, "date": "2026-12-12", "loss": -4, "cover": 5.7}


def test_guard_passes_numbers_backed_by_facts():
    assert guard.unsupported("ఆదాయం ₹3,000. కిస్తీ ₹2,354, 24 నెలలు. నష్టం ₹4. 5.7 రెట్లు.", FACTS) == []
    assert guard.unsupported("ఈ 2 విషయాలు గుర్తుంచుకోండి", FACTS) == []  # small counts are allowed


def test_guard_catches_invented_numbers_in_latin_and_telugu_digits():
    assert guard.unsupported("ఆదాయం ₹3,500", FACTS) == [3500]
    assert guard.unsupported("౨౫ నెలలు", FACTS) == [25]
    assert guard.unsupported("₹1,50,000 లోన్", FACTS) == [150000]
