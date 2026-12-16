"""Rehearsal Room: the assistant plays a bank manager, then coaches each answer using her own records."""
import json

from . import insights, ledger, phrasing, store, te
from .nlu import STR, _enum, _obj
from .replies import reply

SCHEMA = _obj(["rating", "feedback", "better_answer"], rating=_enum("strong", "okay", "needs_work"), feedback=STR,
              better_answer=STR)

TASK = """You are coaching her for a bank loan interview. The bank manager asked QUESTION and she gave ANSWER \
(a speech transcript, so ignore small recognition errors). FACTS are her real records.
Return JSON:
- rating: "strong" if the answer is clear and includes the key facts; "okay" if it partly answers; "needs_work" \
if it is vague, off-topic, or gives numbers that differ from FACTS.
- feedback: two short Telugu sentences spoken to her. First say what was good. Then give the one most useful \
improvement. If she gave a number that differs from FACTS, gently tell her the number from her records.
- better_answer: a model answer in simple Telugu, in the first person, two or three sentences, that she could say \
to the manager. Use only numbers from FACTS. Do not invent savings, assets or family income that are not in FACTS.
TOPIC HINT: """

HINTS = {
    "business": "A good answer names the work, the place, how many years, and the main products.",
    "income": "A good answer gives the average monthly income, expenses and surplus from FACTS.monthly_average, "
              "and says she keeps daily records.",
    "loan": "A good answer states the exact loan amount and the specific purpose from FACTS.loan.",
    "repayment": "A good answer compares the estimated instalment (FACTS.loan.estimated_instalment) with what is "
                 "left each month (FACTS.monthly_average.surplus).",
    "risk": "A good answer is honest and practical: collecting dues owed by customers "
            "(FACTS.dues_from_customers), buying less that month, and setting an instalment aside from the "
            "monthly surplus.",
}


def _facts(user_id: str) -> dict:
    p, snap = store.get_user(user_id)["profile"], insights.snapshot(user_id)
    st = snap["stats"]
    facts = {"business": p.get("business"), "town": p.get("town"), "years_in_business": p.get("years_in_business"),
             "products": [x["name"] for x in sorted(snap["products"], key=lambda x: -x["income"])[:3]],
             "days_of_records": st["span_days"],
             "monthly_average": {k: st[f"monthly_{k}"] for k in ("income", "expense", "surplus")},
             "dues_from_customers": sum(r["amount"] for r in snap["receivables"])}
    if p.get("loan_amount"):
        loan = ledger.repayment(p["loan_amount"], st)
        facts["loan"] = {"amount": loan["amount"], "purpose": p.get("loan_purpose"),
                         "estimated_instalment": loan["emi"], "months": loan["months"]}
    return facts


def _question(index: int) -> dict:
    return reply(te.REHEARSAL_QUESTIONS[index][1], persona="manager", buttons=[(te.BTN_STOP, "rehearsal:stop")])


def start(state: dict) -> list[dict]:
    state.pop("pending", None)
    state["flow"] = {"type": "rehearsal", "index": 0, "turns": []}
    return [reply(te.REHEARSAL_INTRO), _question(0)]


def stop(state: dict) -> list[dict]:
    state.pop("flow", None)
    return [reply(te.REHEARSAL_STOPPED)]


def answer(user_id: str, state: dict, text: str) -> list[dict]:
    """Coach the answer to the current question, then ask the next one or wrap up."""
    flow = state["flow"]
    topic, question = te.REHEARSAL_QUESTIONS[flow["index"]]
    facts = _facts(user_id)
    prompt = (f"{TASK}{HINTS[topic]}\n\nQUESTION: {question}\nANSWER: {text}\n\n"
              f"FACTS (JSON):\n{json.dumps(facts, ensure_ascii=False)}")
    out = phrasing.guarded_json(user_id, prompt, SCHEMA, {**facts, "her_answer": text}, ["feedback", "better_answer"])
    out = out or {"rating": "okay", "feedback": te.REHEARSAL_FEEDBACK_FALLBACK, "better_answer": ""}
    label = te.RATINGS[out["rating"]]
    flow["turns"].append({"question": question, "rating": out["rating"], "rating_label": label})
    flow["index"] += 1
    better = out["better_answer"].strip()
    speech = out["feedback"] + (f" {te.BETTER_ANSWER}: {better}" if better else "")
    replies = [reply(out["feedback"], speech=speech,
                     cards=[{"type": "feedback", "rating": out["rating"], "rating_label": label,
                             "better_label": te.BETTER_ANSWER, "better_answer": better}])]
    if flow["index"] < len(te.REHEARSAL_QUESTIONS):
        replies.append(_question(flow["index"]))
    else:
        state.pop("flow")
        replies.append(reply(te.REHEARSAL_DONE, cards=[{"type": "rehearsal_summary", "turns": flow["turns"]}],
                             buttons=[(te.BTN_AGAIN, "rehearsal:start")]))
    return replies
