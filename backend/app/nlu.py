"""Language understanding: turn a Telugu message or a photo into structured JSON. Extraction only.

Each task has a small schema and its own prompt, which is more reliable on a fast model than one large
schema. The router and the transaction extractor run in parallel because logging is the common case.
"""
import json
from concurrent.futures import ThreadPoolExecutor

from . import nlu_prompts as P
from .ai import gemini

INTENTS = ["log", "product_cost", "summary", "advice", "decision", "baaki", "passport", "schemes", "rehearsal",
           "akka", "profile", "yes", "no", "number", "undo", "delete_data", "stop", "help", "other"]
TRADES = ["tailor", "food", "kirana", "beauty", "dairy", "barber", "washerman", "cobbler", "potter", "carpenter",
          "goldsmith", "blacksmith", "garland_maker", "basket_maker", "toy_maker", "mason", "other"]

STR, NUM, BOOL = {"type": "STRING"}, {"type": "NUMBER"}, {"type": "BOOLEAN"}
_pool = ThreadPoolExecutor(max_workers=8)


def _enum(*values: str) -> dict:
    return {"type": "STRING", "enum": list(values)}


def _obj(required: list[str] | None = None, **props) -> dict:
    """Object schema that keeps the declared field order, so the model writes the quote before the numbers."""
    return {"type": "OBJECT", "properties": props, "propertyOrdering": list(props),
            **({"required": required} if required else {})}


def _arr(items: dict) -> dict:
    return {"type": "ARRAY", "items": items}


TXN = _obj(["quote", "kind"], quote=STR,
           kind=_enum("sale", "expense", "credit_given", "payment_received", "asset_purchase"), item=STR,
           quantity=NUM, unit_price=NUM, amount=NUM, paid_amount=NUM, credit_amount=NUM, counterparty=STR, date=STR,
           category=_enum("material", "rent", "utilities", "transport", "wages", "other"))
ROUTE = _obj(["intent"], intent=_enum(*INTENTS), is_correction=BOOL, number=NUM)
TXNS = _obj(["transactions"], transactions=_arr(TXN))
PRODUCT_COST = _obj(["product", "components"], product=STR,
                    components=_arr(_obj(["name", "cost"], name=STR, cost=NUM)), price=NUM)
DECISION = _obj(["what"], what=STR, cost=NUM, extra_monthly_income=NUM, extra_monthly_cost=NUM,
                funding=_enum("cash", "loan", "unknown"))
PROFILE = _obj(name=STR, business=STR, trade=_enum(*TRADES), town=STR, district=STR,
               state=_enum("telangana", "andhra_pradesh", "other"), area_type=_enum("rural", "urban"),
               gender=_enum("female", "male", "undisclosed"), place=_enum("home", "shop", "street"),
               years_in_business=NUM, shg_member=_enum("yes", "no"), prior_loan=_enum("none", "active", "repaid"),
               loan_amount=NUM, loan_purpose=STR, has_udyam=_enum("yes", "no", "unknown"), number=NUM)
PHOTO = _obj(["doc_type", "transactions"], doc_type=_enum("bill", "ledger_page", "other"), transactions=_arr(TXN),
             unreadable_lines=NUM)


def _context(ctx: dict) -> str:
    j = lambda v: json.dumps(v, ensure_ascii=False)
    return (f"TODAY: {ctx['today']}\nKNOWN PRODUCTS: {j(ctx.get('products', []))}\n"
            f"KNOWN CUSTOMERS: {j(ctx.get('customers', []))}")


def _asked(ctx: dict) -> str:
    return f"THE ASSISTANT JUST ASKED: {ctx['awaiting']}\n" if ctx.get("awaiting") else ""


def route(text: str, ctx: dict) -> dict:
    return gemini.generate_json(f"{P.ROUTE}\n\n{_asked(ctx)}MESSAGE: {text}", ROUTE, system=P.SYSTEM)


def transactions(text: str, ctx: dict) -> list[dict]:
    prompt = f"{P.TXN_RULES}\n\n{P.TXN_EXAMPLES}\n\nNOW THE REAL MESSAGE\n{_context(ctx)}\nMESSAGE: {text}"
    return gemini.generate_json(prompt, TXNS, system=P.SYSTEM).get("transactions", [])


def product_cost(text: str, ctx: dict) -> dict:
    prompt = f"{P.PRODUCT_COST}\n\nNOW THE REAL MESSAGE\n{_context(ctx)}\nMESSAGE: {text}"
    return gemini.generate_json(prompt, PRODUCT_COST, system=P.SYSTEM)


def decision(text: str) -> dict:
    return gemini.generate_json(f"{P.DECISION}\n\nNOW THE REAL MESSAGE\nMESSAGE: {text}", DECISION, system=P.SYSTEM)


def profile(text: str, ctx: dict) -> dict:
    prompt = f"{P.PROFILE}\n\nNOW THE REAL MESSAGE\n{_asked(ctx)}MESSAGE: {text}"
    return gemini.generate_json(prompt, PROFILE, system=P.SYSTEM)


def answer_number(text: str, question: str) -> float | None:
    """The amount or count given in reply to `question`, or None if she gave none or does not know."""
    prompt = (f"THE ASSISTANT ASKED: {question}\nMESSAGE: {text}\n\nReturn the amount or count she gives as her "
              "answer, in digits (నాలుగు వేలు = 4000). Leave `number` out if she gives no number or says she "
              "does not know.")
    return gemini.generate_json(prompt, _obj(number=NUM), system=P.SYSTEM).get("number")


def read_photo(image: bytes, mime: str, ctx: dict) -> dict:
    prompt = f"{P.PHOTO}\n\n{P.TXN_RULES}\n\n{_context(ctx)}"
    return gemini.generate_json(prompt, PHOTO, system=P.SYSTEM, media=(image, mime), smart=True)


def understand(text: str, ctx: dict) -> dict:
    """Route the message and, in parallel, extract transactions in case it is a ledger entry."""
    routed, txns = _pool.submit(route, text, ctx), _pool.submit(transactions, text, ctx)
    result = routed.result()
    if result["intent"] == "log":
        result["transactions"] = txns.result()
    return result
