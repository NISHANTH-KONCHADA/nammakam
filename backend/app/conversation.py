"""Conversation orchestrator: one incoming message (voice, text, photo or button) in, assistant replies out."""
import json
import logging
from urllib.parse import quote

from . import akka, config, guard, insights, ledger, nlu, passport, phrasing, rehearsal, schemes, store, te
from .ai import gemini, sarvam
from .nlu import STR, _arr, _obj
from .replies import reply
from .te import inr

log = logging.getLogger("nammakam.conversation")
PROFILE_FIELDS = set(nlu.PROFILE["properties"]) - {"number"}
NUMERIC_FIELDS = {"loan_amount", "years_in_business"}
# While a profile question is open, these intents are treated as the answer to it.
ANSWER_INTENTS = {"profile", "yes", "no", "number", "other", "advice", "help"}
MENU_INTENTS = {"summary", "baaki", "passport", "schemes", "rehearsal", "akka", "help"}

REMINDER_SCHEMA = _obj(["reminders"], reminders=_arr(_obj(["name", "message"], name=STR, message=STR)))
REMINDER_TASK = (
    "Write one short, polite WhatsApp payment reminder in Telugu for each customer in FACTS.customers, sent by "
    "FACTS.from. Use everyday spoken Telugu (బాకీ, not బకాయి). Warm and respectful, never pushy or threatening. "
    "Do not describe her business or add any detail that is not in FACTS. State the exact amount due with the "
    "rupee sign. Two sentences at most. End with thanks. Return the customer's name exactly as given.")
SCHEMES_TASK = (
    "Tell her which schemes appear to fit her (say సరిపోయేలా ఉంది; do not say she is definitely eligible), from "
    "FACTS.eligible: name each one and say its benefit in one short sentence. If FACTS.not_eligible is present, "
    "name one of them and say why in plain words. Finish by saying these are options to discuss with the bank "
    "or a Bank Sakhi, who make the final decision.")


def public(msg: dict) -> dict:
    """A stored message in the shape the browser needs."""
    p = msg["payload"]
    out = {"id": msg["id"], "role": msg["role"], "kind": msg["kind"], "text": msg["text"],
           "created_at": msg["created_at"], "buttons": p.get("buttons", []), "cards": p.get("cards", []),
           "persona": p.get("persona")}
    if msg["media_path"]:
        out["media_url"] = f"/api/media/{msg['media_path']}"
    if msg["role"] == "bot":
        out["audio_url"] = f"/api/messages/{msg['id']}/audio"
    return out


def greet(user_id: str) -> dict:
    """First message of a new conversation; the reply to it is treated as an introduction."""
    store.save_state(user_id, {"pending": {"type": "onboard"}})
    return store.add_message(user_id, "bot", "text", te.GREETING)


def handle(user_id: str, *, text: str | None = None, action: str | None = None,
           media: tuple[str, str, bytes, str] | None = None) -> dict:
    """Process one incoming message. `media` is (kind, stored file name, bytes, mime type)."""
    user = store.get_user(user_id)
    state = user["state"]
    kind = media[0] if media else "text"
    heard = True
    if kind == "audio":
        try:
            text = sarvam.transcribe(media[2], media[1], media[3])
        except gemini.AIError as e:
            log.warning("transcription failed: %s", e)
            store.log_event(user_id, "ai_error", str(e)[:200])
            text, heard = "", False
    user_msg = store.add_message(user_id, "user", kind, text, media_path=media[1] if media else None)
    try:
        if kind == "audio" and not text:
            replies = [reply(te.NOT_HEARD if heard else te.ERROR)]
        else:
            replies = _dispatch(user, state, kind, text or "", action, media)
    except gemini.AIError as e:
        log.warning("AI failure: %s", e)
        store.log_event(user_id, "ai_error", str(e)[:200])
        replies = [reply(te.ERROR)]
    reset = bool(state.pop("reset", False))
    store.save_state(user_id, state)
    bots = [store.add_message(user_id, "bot", "text", r["text"],
                              payload={k: r[k] for k in ("speech", "buttons", "cards", "persona") if r[k]})
            for r in replies]
    return {"user_message": public(user_msg), "bot_messages": [public(b) for b in bots], "reset": reset}


def _ctx(user_id: str, state: dict) -> dict:
    """What the understanding step needs to know: known names, and the question that is open, if any."""
    customers = sorted({t["counterparty"] for t in store.list_transactions(user_id) if t.get("counterparty")})
    ctx = {"today": store.today(), "products": [p["name"] for p in store.list_products(user_id)],
           "customers": customers}
    pending = state.get("pending") or {}
    if pending.get("type") == "slot":
        ctx["awaiting"] = te.SLOTS[pending["field"]][0]
    elif pending.get("type") == "decision":
        ctx["awaiting"] = te.ASK_COST if pending["need"] == "cost" else te.ASK_EXTRA_INCOME
    elif pending.get("type") == "confirm_txn":
        ctx["awaiting"] = te.IS_IT_RIGHT
    elif pending.get("type") == "onboard":
        ctx["awaiting"] = te.SLOTS["name"][0]
    return ctx


def _wants_stop(text: str) -> bool:
    return len(text.split()) <= 3 and any(w in text.lower() for w in ("ఆపు", "ఆపేయ", "stop"))


def _dispatch(user: dict, state: dict, kind: str, text: str, action: str | None, media) -> list[dict]:
    uid = user["id"]
    if action:
        return _on_action(user, state, action)
    if kind == "image":
        return _on_photo(uid, state, media)
    if (state.get("flow") or {}).get("type") == "rehearsal":
        return rehearsal.stop(state) if _wants_stop(text) else rehearsal.answer(uid, state, text)
    ctx = _ctx(uid, state)
    u = nlu.understand(text, ctx)
    pending = state.get("pending")
    if pending:
        out = _on_pending(user, state, pending, u, text, ctx)
        if out is not None:
            return out
        state.pop("pending", None)  # she moved on to something else
    return _on_intent(user, state, u["intent"], u, text, ctx, "voice" if kind == "audio" else "text")


# ------------------------------------------------------------ buttons

def _on_action(user: dict, state: dict, action: str) -> list[dict]:
    """Buttons carry their meaning in the action string, so no model call is needed."""
    uid = user["id"]
    name, _, arg = action.partition(":")
    pending = state.get("pending") or {}
    if name == "confirm":
        return _confirm(uid, state, arg)
    if name == "reject":
        return _reject(uid, state, arg)
    if name == "slot":
        field, _, value = arg.partition(":")
        allowed = {v for _, v in te.SLOTS.get(field, ("", None))[1] or []}
        if value not in allowed:
            return [reply(te.NOT_UNDERSTOOD)]
        user["profile"][field] = int(value) if field in NUMERIC_FIELDS else value
        store.save_profile(uid, user["profile"])
        return _next_slot(user, state, pending.get("then", "passport"))
    if name == "decision" and pending.get("type") == "decision":
        return _decide(user, state, pending["data"], pending["asked"] + [pending["need"]])
    if name == "akka":
        state.pop("pending", None)
        return akka.introduce(uid, user["profile"]) if arg == "yes" else akka.decline(uid)
    if name == "delete":
        state.pop("pending", None)
        return _wipe(uid, state) if arg == "yes" else [reply(te.CANCELLED)]
    if name == "rehearsal":
        return rehearsal.start(state) if arg == "start" else rehearsal.stop(state)
    if name == "menu" and arg in MENU_INTENTS:
        state.pop("flow", None)
        state.pop("pending", None)
        return _on_intent(user, state, arg, {}, "", _ctx(uid, state), "text")
    return [reply(te.NOT_UNDERSTOOD)]


# ------------------------------------------------- open questions

def _on_pending(user: dict, state: dict, pending: dict, u: dict, text: str, ctx: dict) -> list[dict] | None:
    """Treat the message as the answer to the open question. None means it was about something else."""
    uid, kind, intent = user["id"], pending["type"], u["intent"]
    if kind == "confirm_txn":
        if intent == "yes":
            return _confirm(uid, state, pending["batch"])
        if intent in ("no", "undo"):
            return _reject(uid, state, pending["batch"])
        if intent == "log" and u.get("is_correction"):
            store.delete_batch(uid, pending["batch"])
        return None
    if kind == "onboard" and _is_answer(u):
        _merge_profile(user, nlu.profile(text, ctx))
        state.pop("pending")
        name = user["profile"].get("name")
        return [reply(te.WELCOME.format(name=name) if name else te.WELCOME_NO_NAME)]
    if kind == "slot" and _is_answer(u, pending["field"] in NUMERIC_FIELDS):
        return _fill_slot(user, state, pending, intent, text, ctx)
    if kind == "decision":
        if intent == "decision":  # she restated it with more detail
            more = {k: v for k, v in nlu.decision(text).items() if v is not None and k != "what"}
            return _decide(user, state, {**pending["data"], **more}, pending["asked"])
        if _is_answer(u, True):
            number = u.get("number")
            if number is None:
                number = nlu.answer_number(text, ctx["awaiting"])
            if number is None and intent == "log":
                return None  # no amount in it: she really was logging something
            data = {**pending["data"], pending["need"]: number}
            return _decide(user, state, data, pending["asked"] + [pending["need"]])
    if kind == "consent_akka" and intent in ("yes", "no"):
        state.pop("pending")
        return akka.introduce(uid, user["profile"]) if intent == "yes" else akka.decline(uid)
    if kind == "confirm_delete" and intent in ("yes", "no"):
        state.pop("pending")
        return _wipe(uid, state) if intent == "yes" else [reply(te.CANCELLED)]
    return None


def _is_answer(u: dict, numeric: bool = False) -> bool:
    """Whether a message answers the open question. The router sometimes mistakes an answer for a ledger
    entry, so "log" counts as an answer when a number was asked for or when no usable entry was extracted."""
    if u["intent"] in ANSWER_INTENTS:
        return True
    if u["intent"] != "log":
        return False
    return numeric or not any(ledger.normalise(t, store.today()) for t in u.get("transactions", []))


def _merge_profile(user: dict, data: dict) -> None:
    """Copy extracted facts into the profile; anything the model did not return is left untouched."""
    profile = user["profile"]
    for key in PROFILE_FIELDS:
        value = data.get(key)
        if value not in (None, ""):
            profile[key] = round(value) if key in NUMERIC_FIELDS else value
    if profile.get("business") and not profile.get("trade"):
        profile["trade"] = "other"
    store.save_profile(user["id"], profile)


def _slot_question(field: str, intro: str = "") -> dict:
    question, options = te.SLOTS[field]
    return reply(f"{intro} {question}".strip(), buttons=[(label, f"slot:{field}:{v}") for label, v in options or []])


def _next_slot(user: dict, state: dict, then: str, intro: str = "") -> list[dict]:
    """Ask the next missing profile question, or finish what the questions were for."""
    missing = schemes.missing_fields(user["profile"])
    if missing:
        state["pending"] = {"type": "slot", "field": missing[0], "then": then}
        return [_slot_question(missing[0], intro)]
    state.pop("pending", None)
    return _passport(user) if then == "passport" else _schemes(user)


def _fill_slot(user: dict, state: dict, pending: dict, intent: str, text: str, ctx: dict) -> list[dict]:
    """A spoken or typed answer to a profile question. One answer may fill several fields."""
    field, profile = pending["field"], user["profile"]
    data = nlu.profile(text, ctx)
    _merge_profile(user, data)
    if profile.get(field) is None:
        options = {v for _, v in te.SLOTS[field][1] or []}
        if field in NUMERIC_FIELDS:
            if data.get("number") is not None:
                profile[field] = round(data["number"])
        elif field == "prior_loan" and intent == "no":
            profile[field] = "none"
        elif intent in options:
            profile[field] = intent
        elif not options and text.strip():
            profile[field] = text.strip()[:80]
        store.save_profile(user["id"], profile)
    if profile.get(field) is None:
        return [_slot_question(field)]  # not answered yet: ask again
    return _next_slot(user, state, pending["then"])


# ------------------------------------------------------------ intents

def _on_intent(user: dict, state: dict, intent: str, u: dict, text: str, ctx: dict, source: str) -> list[dict]:
    uid = user["id"]
    if intent == "log":
        return _log(uid, state, u.get("transactions", []), source)
    if intent == "product_cost":
        return _product_cost(uid, text, ctx)
    if intent == "summary":
        return _summary(uid)
    if intent == "advice":
        return _advice(user, text)
    if intent == "decision":
        return _decide(user, state, nlu.decision(text), [])
    if intent == "baaki":
        return _baaki(user)
    if intent in ("passport", "schemes"):
        if intent == "passport" and not store.list_transactions(uid):
            return [reply(te.NO_RECORDS)]
        return _next_slot(user, state, intent, te.PASSPORT_NEEDS)
    if intent == "rehearsal":
        return rehearsal.start(state)
    if intent == "akka":
        return akka.ask_consent(state)
    if intent == "profile":
        _merge_profile(user, nlu.profile(text, ctx))
        return [reply(te.PROFILE_SAVED)]
    if intent == "undo":
        return _undo(uid, state)
    if intent == "delete_data":
        state["pending"] = {"type": "confirm_delete"}
        return [reply(te.DELETE_ASK, buttons=[(te.BTN_DELETE, "delete:yes"), (te.BTN_KEEP, "delete:no")])]
    return [reply(te.HELP, speech=te.HELP_SPEECH)]


def _log(uid: str, state: dict, raw: list[dict], source: str, head: str = te.NOTED_HEAD) -> list[dict]:
    """Save extracted entries as pending and read them back for confirmation."""
    today = store.today()
    items = [t for t in (ledger.normalise(r, today) for r in raw) if t]
    if not items:
        return [reply(te.NOT_UNDERSTOOD)]
    batch = store.add_transactions(uid, items, source)
    for t in items:
        if t["kind"] == "sale" and t["item"]:
            price = t["unit_price"] or (t["amount"] / t["quantity"] if t["quantity"] else None)
            store.upsert_product(uid, t["item"], price=price)
    state["pending"] = {"type": "confirm_txn", "batch": batch}
    text = "\n".join([head, *map(te.txn_line, items), te.IS_IT_RIGHT])
    speech = ". ".join(map(te.txn_speech, items)) + f" {te.NOTED_SPEECH} {te.IS_IT_RIGHT}"
    return [reply(text, speech=speech, buttons=[(te.BTN_OK, f"confirm:{batch}"), (te.BTN_WRONG, f"reject:{batch}")])]


def _confirm(uid: str, state: dict, batch: str) -> list[dict]:
    if (state.get("pending") or {}).get("batch") == batch:
        state.pop("pending")
    if not store.confirm_batch(uid, batch):
        return [reply(te.CANCELLED)]
    today = store.today()
    t = ledger.totals(store.list_transactions(uid), today, today)
    text = te.CONFIRMED.format(income=inr(t["income"]), expense=inr(t["expense"]))
    # Ask once per product what it costs to make, so a per-unit profit can be worked out.
    costs = {p["name"]: p["unit_cost"] for p in store.list_products(uid)}
    asked = state.setdefault("asked_cost", [])
    for x in store.list_batch(uid, batch):
        if x["kind"] == "sale" and x["item"] and costs.get(x["item"]) is None and x["item"] not in asked:
            asked.append(x["item"])
            text += "\n\n" + te.ASK_MAKING_COST.format(name=x["item"])
            break
    return [reply(text)]


def _reject(uid: str, state: dict, batch: str) -> list[dict]:
    if (state.get("pending") or {}).get("batch") == batch:
        state.pop("pending")
    store.delete_batch(uid, batch)
    return [reply(te.REJECTED)]


def _undo(uid: str, state: dict) -> list[dict]:
    batch = store.last_batch_id(uid)
    if not batch:
        return [reply(te.NOTHING_TO_UNDO)]
    store.delete_batch(uid, batch)
    state.pop("pending", None)
    return [reply(te.UNDO_DONE)]


def _on_photo(uid: str, state: dict, media) -> list[dict]:
    data = nlu.read_photo(media[2], media[3], _ctx(uid, state))
    if not data.get("transactions"):
        return [reply(te.NO_TXN_IN_PHOTO)]
    replies = _log(uid, state, data["transactions"], "photo", te.PHOTO_HEAD)
    if data.get("unreadable_lines"):
        replies[0]["text"] += "\n" + te.PHOTO_UNREADABLE.format(n=round(data["unreadable_lines"]))
    return replies


def _product_cost(uid: str, text: str, ctx: dict) -> list[dict]:
    """Record what one unit costs to make. The model lists the parts; code adds them up."""
    d = nlu.product_cost(text, ctx)
    parts = [{"name": c["name"], "cost": round(c["cost"])} for c in d.get("components", []) if c.get("cost", 0) > 0]
    name = (d.get("product") or "").strip()
    if not name or not parts:
        return [reply(te.NOT_UNDERSTOOD)]
    cost = sum(c["cost"] for c in parts)
    store.upsert_product(uid, name, price=d.get("price"), unit_cost=cost, components=parts)
    row = next(p for p in ledger.product_margins(store.list_products(uid), store.list_transactions(uid))
               if p["name"] == name)
    if row["price"] is None:
        return [reply(te.PRICE_UNKNOWN.format(name=name, cost=inr(cost)))]
    template = te.COST_PROFIT if row["margin"] >= 0 else te.COST_LOSS
    text = template.format(name=name, cost=inr(cost), price=inr(row["price"]), margin=inr(row["margin"]),
                           loss=inr(-row["margin"]))
    if "suggested_price" in row:
        text += te.COST_RAISE.format(suggested=inr(row["suggested_price"]))
    return [reply(text)]


def _summary(uid: str) -> list[dict]:
    snap = insights.snapshot(uid)
    if not snap["txns"]:
        return [reply(te.NO_RECORDS)]
    facts = insights.brief_facts(snap)
    return [reply(phrasing.say(uid, insights.BRIEF_TASK, facts, insights.brief_fallback(facts)))]


def _advice(user: dict, question: str) -> list[dict]:
    p, snap = user["profile"], insights.snapshot(user["id"])
    facts = {"QUESTION": question, "business": p.get("business"), "town": p.get("town"),
             "runs_from": p.get("place"), "products": [x["name"] for x in snap["products"]][:5]}
    if snap["txns"]:
        facts["monthly_income"] = snap["stats"]["monthly_income"]
    return [reply(phrasing.say(user["id"], insights.ADVICE_TASK, facts, insights.ADVICE_FALLBACK, max_sentences=5))]


def _decide(user: dict, state: dict, d: dict, asked: list[str]) -> list[dict]:
    """'Should I buy this?': ask for what is missing (once each), then test it against her own records."""
    uid = user["id"]
    snap = insights.snapshot(uid)
    if not snap["txns"]:
        state.pop("pending", None)
        return [reply(te.NO_RECORDS_DECISION)]
    if d.get("cost") is None:
        if "cost" in asked:
            state.pop("pending", None)
            return [reply(te.NOT_UNDERSTOOD)]
        state["pending"] = {"type": "decision", "need": "cost", "data": d, "asked": asked}
        return [reply(te.ASK_COST)]
    if d.get("extra_monthly_income") is None and "extra_monthly_income" not in asked:
        state["pending"] = {"type": "decision", "need": "extra_monthly_income", "data": d, "asked": asked}
        return [reply(te.ASK_EXTRA_INCOME, buttons=[(te.DONT_KNOW, "decision:unknown")])]
    state.pop("pending", None)
    dues = sum(r["amount"] for r in snap["receivables"])
    facts = {"what": d.get("what") or "", **ledger.decision_test(
        d["cost"], d.get("extra_monthly_income"), d.get("extra_monthly_cost"), d.get("funding") or "unknown",
        snap["stats"], dues)}
    text = phrasing.say(uid, insights.DECISION_TASK, facts, insights.decision_fallback(facts), max_sentences=6)
    return [reply(text, cards=[{"type": "decision", **facts}])]


def _reminders(user: dict, dues: list[dict]) -> dict[str, str]:
    """Draft one reminder per customer. Any draft that fails the number guard is replaced by the template."""
    p = user["profile"]
    me = p.get("name") or ""
    drafts = {r["name"]: te.REMINDER.format(name=r["name"], me=me, amount=inr(r["amount"])) for r in dues}
    facts = {"from": me, "business": p.get("business"),
             "customers": [{"name": r["name"], "amount_due": r["amount"]} for r in dues]}
    try:
        prompt = f"{REMINDER_TASK}\n\nFACTS (JSON):\n{json.dumps(facts, ensure_ascii=False)}"
        out = gemini.generate_json(prompt, REMINDER_SCHEMA, system=phrasing.VOICE, temperature=0.5)
    except gemini.AIError as e:
        log.warning("reminder drafting failed: %s", e)
        return drafts
    amounts = {r["name"]: r["amount"] for r in dues}
    for item in out.get("reminders", []):
        name, message = item.get("name"), (item.get("message") or "").strip()
        ok = bool(name in amounts and message and not _bad_reminder(message, amounts[name]))
        store.log_event(user["id"], "phrase_ok" if ok else "phrase_fallback", "reminder")
        if ok:
            drafts[name] = message
    return drafts


def _bad_reminder(message: str, amount: float) -> bool:
    """True if a reminder is unusable: it must state the amount due and no other number."""
    return bool(guard.unsupported(message, amount)) or amount not in guard.numbers_in(message)


def _baaki(user: dict) -> list[dict]:
    dues = insights.snapshot(user["id"])["receivables"]
    if not dues:
        return [reply(te.NO_BAAKI)]
    named = [r for r in dues if r["name"] != ledger.UNKNOWN][:5]
    drafts = _reminders(user, named) if named else {}
    items = [{"name": r["name"], "amount": r["amount"], "days": r["days"], "message": drafts[r["name"]],
              "share_url": "https://wa.me/?text=" + quote(drafts[r["name"]])} for r in named]
    head = te.BAAKI_HEAD.format(total=inr(sum(r["amount"] for r in dues)))
    lines = [f"• {r['name'] if r['name'] != ledger.UNKNOWN else te.UNKNOWN_PERSON}: ₹{inr(r['amount'])} "
             f"({r['days']} {te.DAYS})" for r in dues[:6]]
    return [reply("\n".join([head, *lines]), speech=head, cards=[{"type": "reminders", "items": items}])]


def _passport(user: dict) -> list[dict]:
    uid = user["id"]
    doc = passport.build(uid, narrative=False)
    _warm_narrative(uid)
    facts = passport.ready_facts(doc)
    fallback = te.PASSPORT_READY.format(days=facts["days_of_records"], income=inr(facts["monthly_income"]),
                                        surplus=inr(facts["monthly_surplus"]))
    fallback += te.PASSPORT_THIN if facts["records_are_short"] else ""
    text = phrasing.say(uid, passport.READY_TASK, facts, fallback, max_sentences=5)
    eligible = [s["name_te"] for s in doc["schemes"] if s["status"] == schemes.ELIGIBLE and s["kind"] == "loan"]
    card = {"type": "document", "title": te.PASSPORT_TITLE, "subtitle": te.PASSPORT_SUB, "schemes": eligible}
    return [reply(text, cards=[card], buttons=[(te.BTN_REHEARSE, "rehearsal:start")])]


def _warm_narrative(uid: str) -> None:
    """Write the English report in the background so it is ready when the Passport is opened."""
    nlu._pool.submit(passport.build, uid)


def _schemes(user: dict) -> list[dict]:
    uid = user["id"]
    found = schemes.match(user["profile"])
    eligible = [s for s in found if s["status"] == schemes.ELIGIBLE]
    if not eligible:
        return [reply(te.SCHEMES_NONE)]
    facts = {"eligible": [{"name": s["name_te"], "benefit": s["headline"]} for s in eligible],
             "not_eligible": [{"name": s["name_te"], "reason": s["reasons"][0]}
                              for s in found if s["status"] == schemes.NOT_ELIGIBLE][:2]}
    fallback = te.SCHEMES_FALLBACK.format(names=", ".join(s["name_te"] for s in eligible))
    text = phrasing.say(uid, SCHEMES_TASK, facts, fallback, max_sentences=6)
    items = [{k: s[k] for k in ("id", "name", "name_te", "status", "headline")} for s in found]
    return [reply(text, cards=[{"type": "schemes", "items": items}],
                  buttons=[(te.BTN_PASSPORT, "menu:passport")])]


def _wipe(uid: str, state: dict) -> list[dict]:
    """Delete everything she has shared, including voice notes and photos on disk."""
    for name in store.wipe_user(uid):
        (config.MEDIA_DIR / name).unlink(missing_ok=True)
    state.clear()
    state.update({"pending": {"type": "onboard"}, "reset": True})
    return [reply(te.DELETE_DONE), reply(te.GREETING)]
