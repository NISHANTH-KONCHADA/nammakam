"""Conversation flows with the understanding step faked, so the logic is tested without any network."""
from app import conversation as C
from app import demo, nlu, phrasing, store, te
from app.ai import gemini


def send(uid, text="…", action=None):
    return C.handle(uid, text=text, action=action)["bot_messages"]


def understood(monkeypatch, **result):
    monkeypatch.setattr(nlu, "understand", lambda text, ctx: dict(result))


SALE = {"kind": "sale", "item": "బ్లౌజు", "quantity": 12, "unit_price": 250, "quote": "12 బ్లౌజులు"}
THREAD = {"kind": "expense", "item": "దారం", "amount": 300}


def test_entries_are_read_back_and_saved_only_as_pending_until_confirmed(uid, monkeypatch):
    understood(monkeypatch, intent="log", transactions=[SALE, THREAD])
    [bot] = send(uid)
    assert "₹3,000" in bot["text"] and "₹300" in bot["text"]
    assert [b["action"].split(":")[0] for b in bot["buttons"]] == ["confirm", "reject"]
    assert {t["status"] for t in store.list_transactions(uid)} == {"pending"}
    [done] = send(uid, te.BTN_OK, bot["buttons"][0]["action"])
    assert {t["status"] for t in store.list_transactions(uid)} == {"confirmed"}
    assert "₹3,000" in done["text"] and te.ASK_MAKING_COST.format(name="బ్లౌజు") in done["text"]


def test_rejecting_removes_the_entries(uid, monkeypatch):
    understood(monkeypatch, intent="log", transactions=[SALE])
    [bot] = send(uid)
    [reply] = send(uid, te.BTN_WRONG, bot["buttons"][1]["action"])
    assert reply["text"] == te.REJECTED and store.list_transactions(uid) == []


def test_a_spoken_yes_confirms_and_a_correction_replaces(uid, monkeypatch):
    understood(monkeypatch, intent="log", transactions=[SALE])
    send(uid)
    understood(monkeypatch, intent="log", is_correction=True, transactions=[{**SALE, "quantity": 10}])
    send(uid)
    assert [t["amount"] for t in store.list_transactions(uid)] == [2500]
    understood(monkeypatch, intent="yes")
    send(uid)
    assert [t["status"] for t in store.list_transactions(uid)] == ["confirmed"]


def test_introduction_fills_the_profile(uid, monkeypatch):
    C.greet(uid)
    understood(monkeypatch, intent="profile")
    monkeypatch.setattr(nlu, "profile", lambda text, ctx: {"name": "లక్ష్మి", "business": "టైలరింగ్",
                                                             "trade": "tailor", "years_in_business": 6.0})
    [bot] = send(uid)
    assert "లక్ష్మి" in bot["text"] and store.get_user(uid)["profile"]["years_in_business"] == 6


def test_passport_asks_only_what_is_missing_then_delivers(uid, monkeypatch):
    demo.seed(uid)
    profile = store.get_user(uid)["profile"]
    del profile["shg_member"], profile["loan_amount"]
    store.save_profile(uid, profile)
    [q1] = send(uid, "📄", "menu:passport")
    assert te.SLOTS["shg_member"][0] in q1["text"]
    [q2] = send(uid, te.YES, q1["buttons"][0]["action"])
    assert q2["text"] == te.SLOTS["loan_amount"][0]
    understood(monkeypatch, intent="number", number=50000)
    monkeypatch.setattr(nlu, "profile", lambda text, ctx: {"number": 50000})
    [ready] = send(uid, "యాభై వేలు")
    card = ready["cards"][0]
    assert card["type"] == "document" and "ప్రధాన మంత్రి ముద్ర యోజన" in card["schemes"]
    assert store.get_user(uid)["profile"]["loan_amount"] == 50000


def test_slot_buttons_accept_only_offered_values(uid):
    [bot] = send(uid, "x", "slot:state:mars")
    assert bot["text"] == te.NOT_UNDERSTOOD and "state" not in store.get_user(uid)["profile"]


def test_decision_asks_for_missing_numbers_then_tests_against_her_records(uid, monkeypatch):
    demo.seed(uid)
    understood(monkeypatch, intent="decision")
    monkeypatch.setattr(nlu, "decision", lambda text: {"what": "రెండో కుట్టు మిషన్", "funding": "unknown"})
    assert send(uid)[0]["text"] == te.ASK_COST
    understood(monkeypatch, intent="number", number=22000)
    assert send(uid)[0]["text"] == te.ASK_EXTRA_INCOME
    understood(monkeypatch, intent="number", number=4000)
    [verdict] = send(uid)
    card = verdict["cards"][0]
    assert (card["type"], card["cost"], card["payback_months"], card["verdict"]) == ("decision", 22000, 6, "go")
    assert "₹22,000" in verdict["text"]


def test_decision_without_records_declines_to_guess(uid, monkeypatch):
    understood(monkeypatch, intent="decision")
    monkeypatch.setattr(nlu, "decision", lambda text: {"what": "ఫ్రిజ్", "cost": 15000})
    assert send(uid)[0]["text"] == te.NO_RECORDS_DECISION


def test_product_cost_is_added_up_in_code(uid, monkeypatch):
    understood(monkeypatch, intent="product_cost")
    monkeypatch.setattr(nlu, "product_cost", lambda text, ctx: {
        "product": "లైనింగ్ బ్లౌజు", "price": 250,
        "components": [{"name": "గుడ్డ", "cost": 110}, {"name": "దారం", "cost": 24}, {"name": "కూలీ", "cost": 120}]})
    [bot] = send(uid)
    assert all(x in bot["text"] for x in ("₹254", "₹250", "₹4", "₹300"))


def test_baaki_reminders_state_each_exact_amount(uid):
    demo.seed(uid)
    [bot] = send(uid, "💰", "menu:baaki")
    items = bot["cards"][0]["items"]
    assert [(i["name"], i["amount"]) for i in items] == [("అనిత", 700), ("సరోజ", 400), ("రమ", 250)]
    assert all(f"₹{i['amount']}" in i["message"] and i["share_url"].startswith("https://wa.me/") for i in items)
    assert "₹1,350" in bot["text"]


def test_akka_introduction_needs_consent(uid):
    demo.seed(uid)
    send(uid, "🤝", "menu:akka")
    assert store.list_consents(uid) == []
    assert send(uid, te.BTN_AKKA_NO, "akka:no")[0]["text"] == te.AKKA_DECLINED
    send(uid, "🤝", "menu:akka")
    [intro] = send(uid, te.BTN_AKKA_YES, "akka:yes")
    card = intro["cards"][0]
    assert card["type"] == "akka" and card["trade"] == "tailor" and card["sample_note"]
    assert [c["granted"] for c in store.list_consents(uid)] == [False, True]


def test_rehearsal_asks_every_question_in_the_manager_voice(uid):
    demo.seed(uid)
    intro, question = send(uid, "🏦", "menu:rehearsal")
    assert question["persona"] == "manager" and intro["persona"] is None
    for _ in te.REHEARSAL_QUESTIONS:
        replies = send(uid, "నేను టైలరింగ్ చేస్తాను")
    assert len(replies[-1]["cards"][0]["turns"]) == len(te.REHEARSAL_QUESTIONS)
    assert "flow" not in store.get_user(uid)["state"]


def test_deleting_data_removes_everything(uid):
    demo.seed(uid)
    send(uid, "hello", "menu:help")
    out = C.handle(uid, text=te.BTN_DELETE, action="delete:yes")
    user = store.get_user(uid)
    assert out["reset"] and store.list_transactions(uid) == [] and user["profile"] == {}
    assert [m["text"] for m in store.list_messages(uid)] == [te.DELETE_DONE, te.GREETING]


def test_number_guard_replaces_a_reply_with_an_invented_number(uid, monkeypatch):
    monkeypatch.setattr(gemini, "generate_text", lambda *a, **k: "మీ ఆదాయం ₹99,999")
    assert phrasing.say(uid, "task", {"income": 3000}, "FALLBACK") == "FALLBACK"
    monkeypatch.setattr(gemini, "generate_text", lambda *a, **k: "మీ ఆదాయం ₹3,000")
    assert phrasing.say(uid, "task", {"income": 3000}, "FALLBACK") == "మీ ఆదాయం ₹3,000"
    assert store.event_counts(uid) == {"phrase_fallback": 1, "phrase_ok": 1}


def test_ai_outage_gives_a_polite_error(uid, monkeypatch):
    def down(text, ctx):
        raise gemini.AIError("down")
    monkeypatch.setattr(nlu, "understand", down)
    assert send(uid)[0]["text"] == te.ERROR


def test_an_answer_misread_as_a_ledger_entry_still_answers_the_open_question(uid, monkeypatch):
    """Found in live testing: the router labelled 'నెలకు నాలుగు వేలు ఎక్కువ వస్తుంది' as a ledger entry."""
    demo.seed(uid)
    understood(monkeypatch, intent="decision")
    monkeypatch.setattr(nlu, "decision", lambda text: {"what": "కుట్టు మిషన్", "cost": 22000})
    assert send(uid)[0]["text"] == te.ASK_EXTRA_INCOME
    understood(monkeypatch, intent="log", transactions=[])
    monkeypatch.setattr(nlu, "answer_number", lambda text, question: 4000)
    assert send(uid)[0]["cards"][0]["payback_months"] == 6


def test_a_numeric_profile_answer_misread_as_a_sale_is_not_logged(uid, monkeypatch):
    demo.seed(uid)
    profile = store.get_user(uid)["profile"]
    del profile["loan_amount"]
    store.save_profile(uid, profile)
    before = len(store.list_transactions(uid))
    send(uid, "📄", "menu:passport")
    understood(monkeypatch, intent="log", transactions=[{"kind": "sale", "amount": 50000}])
    monkeypatch.setattr(nlu, "profile", lambda text, ctx: {"loan_amount": 50000})
    [ready] = send(uid, "యాభై వేలు కావాలి")
    assert ready["cards"][0]["type"] == "document" and len(store.list_transactions(uid)) == before
