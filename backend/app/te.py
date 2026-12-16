"""Every fixed Telugu string in one place, so a native speaker can review and edit them easily."""
import re

GREETING = ("నమస్కారం! నేను నమ్మకం 🙏\n"
            "మీ వ్యాపారానికి తోడుగా ఉంటాను. రోజూ మీ అమ్మకాలు, ఖర్చులు వాయిస్ మెసేజ్‌లో చెప్పండి. నేను పద్దు రాసిపెడతాను.\n"
            "ముందుగా మీ పేరు, మీరు చేసే వ్యాపారం, మీ ఊరు చెప్తారా?")
WELCOME = ("నమస్కారం {name} గారు! మిమ్మల్ని కలవడం సంతోషం.\n"
           "ఇప్పుడు ఈ రోజు అమ్మకాలు, ఖర్చులు చెప్పండి. ఉదాహరణకు: "
           "\"ఈ రోజు 5 బ్లౌజులు అమ్మాను, ఒక్కొక్కటి 150. దారం 80 రూపాయలకు కొన్నాను.\"")
HELP = ("నేను మీకు ఇలా సహాయం చేస్తాను:\n"
        "🎤 అమ్మకాలు, ఖర్చులు చెప్తే పద్దు రాస్తాను\n"
        "📷 బిల్లు ఫోటో పంపితే అందులోని వివరాలు రాస్తాను\n"
        "📊 వ్యాపారం ఎలా నడుస్తోందో చెప్తాను\n"
        "💰 బాకీలు గుర్తు చేయడానికి మెసేజ్ రాస్తాను\n"
        "📄 లోన్ కోసం కాగితాలు తయారు చేస్తాను\n"
        "🏦 బ్యాంక్ మేనేజర్‌తో మాట్లాడటం ప్రాక్టీస్ చేయిస్తాను\n"
        "🤝 లోన్ తీసుకున్న అక్కను పరిచయం చేస్తాను")
HELP_SPEECH = ("నేను మీ పద్దు రాస్తాను, వ్యాపారం ఎలా నడుస్తోందో చెప్తాను, బాకీలు గుర్తు చేస్తాను, "
               "లోన్ కోసం కాగితాలు తయారు చేస్తాను, బ్యాంక్ మేనేజర్‌తో మాట్లాడటం ప్రాక్టీస్ చేయిస్తాను.")

NOT_UNDERSTOOD = "క్షమించండి, సరిగ్గా అర్థం కాలేదు. మళ్ళీ ఒకసారి చెప్తారా?"
NOT_HEARD = "మీ మాట సరిగ్గా వినపడలేదు. మళ్ళీ ఒకసారి చెప్తారా?"
ERROR = "క్షమించండి, ఇప్పుడు చిన్న ఇబ్బంది వచ్చింది. కాసేపటి తర్వాత మళ్ళీ ప్రయత్నించండి."
NO_RECORDS = "ఇంకా పద్దులో ఏమీ లేదు. ఈ రోజు అమ్మకాలు, ఖర్చులు చెప్పండి. అక్కడి నుంచి మొదలుపెడదాం."
NO_TXN_IN_PHOTO = "ఈ ఫోటోలో అమ్మకాలు, ఖర్చుల వివరాలు కనపడలేదు. బిల్లు లేదా పద్దు పుస్తకం ఫోటో స్పష్టంగా తీసి పంపండి."
PHOTO_HEAD = "ఫోటోలో ఇవి కనిపించాయి:"
NOTED_HEAD = "ఇలా రాసుకున్నాను:"
IS_IT_RIGHT = "సరైనదేనా?"
CONFIRMED = "పద్దులో చేర్చాను ✅\nఈ రోజు ఇప్పటివరకు అమ్మకాలు ₹{income}, ఖర్చులు ₹{expense}."
REJECTED = "సరే, అది తీసేశాను. మళ్ళీ ఒకసారి నెమ్మదిగా చెప్తారా?"
UNDO_DONE = "చివరిగా రాసినది తీసేశాను."
NOTHING_TO_UNDO = "తీసేయడానికి ఏమీ లేదు."
NO_BAAKI = "ప్రస్తుతం మీకు ఎవరి దగ్గరా బాకీ రావాల్సింది లేదు 👍"
BAAKI_HEAD = "మీకు రావాల్సిన బాకీ మొత్తం ₹{total}. గుర్తు చేయడానికి మెసేజ్‌లు రాశాను. పంపాలనుకున్నది నొక్కండి."
REMINDER = "నమస్కారం {name} గారు. {me} దగ్గర మీ బాకీ ₹{amount} ఉంది. వీలు చూసుకుని ఇవ్వగలరు. ధన్యవాదాలు 🙏"
DELETE_ASK = "మీ పద్దు, మెసేజ్‌లు, వివరాలు అన్నీ శాశ్వతంగా తొలగిపోతాయి. తొలగించమంటారా?"
DELETE_DONE = "మీ డేటా మొత్తం తొలగించాను."
CANCELLED = "సరే, అలాగే ఉంచాను."
ASK_EXTRA_INCOME = "దీని వల్ల నెలకు ఎంత అదనపు ఆదాయం వస్తుందని అనుకుంటున్నారు?"
ASK_COST = "దానికి ఎంత ఖర్చు అవుతుంది?"
DONT_KNOW = "తెలియదు"
PRICE_UNKNOWN = "{name} తయారీ ఖర్చు ₹{cost} అని రాసుకున్నాను. అమ్మే ధర చెప్తే లాభం లెక్కిస్తాను."
COST_PROFIT = "{name} తయారీ ఖర్చు ₹{cost}, అమ్మే ధర ₹{price}. ఒక్కో దానిపై ₹{margin} మిగులుతుంది."
COST_LOSS = "{name} తయారీ ఖర్చు ₹{cost}, అమ్మే ధర ₹{price}. ఒక్కో దానిపై ₹{loss} నష్టం వస్తోంది."
COST_RAISE = " ధర ₹{suggested} చేస్తే బాగుంటుంది."

YES, NO = "అవును", "కాదు"
BTN_OK, BTN_WRONG = "✅ సరే", "❌ తప్పు"
BTN_DELETE = "అవును, తొలగించు"
BTN_KEEP = "వద్దు"
UNKNOWN_PERSON = "పేరు తెలియదు"

PASSPORT_NEEDS = "మీ కాగితాలు తయారు చేయడానికి కొన్ని వివరాలు కావాలి."
PASSPORT_TITLE = "నమ్మకం పాస్‌పోర్ట్"
PASSPORT_SUB = "క్యాష్ ఫ్లో • ప్రాజెక్ట్ రిపోర్ట్ • ఉద్యమ్ డ్రాఫ్ట్ • పథకాలు"
PASSPORT_READY = ("మీ నమ్మకం పాస్‌పోర్ట్ సిద్ధం. {days} రోజుల పద్దు ప్రకారం మీకు నెలకు సుమారు ₹{income} ఆదాయం, "
                  "₹{surplus} మిగులు ఉంది. దీన్ని బ్యాంకులో లేదా బ్యాంక్ సఖికి చూపించవచ్చు. "
                  "లోన్ వస్తుందో లేదో బ్యాంకే నిర్ణయిస్తుంది.")
PASSPORT_THIN = " ఇంకా కొన్ని రోజులు పద్దు రాస్తే ఇది మరింత బలంగా ఉంటుంది."
SCHEMES_FALLBACK = "మీకు సరిపోయే పథకాలు: {names}. వివరాలు పాస్‌పోర్ట్‌లో ఉన్నాయి."
SCHEMES_NONE = "ప్రస్తుతం ఇచ్చిన వివరాల ప్రకారం సరిపోయే పథకం కనపడలేదు. బ్యాంక్ సఖిని లేదా మీ-సేవ కేంద్రాన్ని అడిగి చూడండి."


def inr(n: float) -> str:
    """Indian digit grouping: 123456 -> 1,23,456."""
    n = round(n)
    sign, s = ("-" if n < 0 else ""), str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
        s = f"{head},{tail}"
    return sign + s


def _qty(q: float | None) -> str:
    return f"{q:g}" if q else ""


def txn_line(t: dict) -> str:
    """One ledger entry as shown in the chat bubble."""
    money, item, who = f"₹{inr(t['amount'])}", t.get("item"), t.get("counterparty") or UNKNOWN_PERSON
    if t["kind"] == "sale":
        line = f"• అమ్మకం: {item or 'సరుకు'}{' × ' + _qty(t['quantity']) if t.get('quantity') else ''} = {money}"
        if t.get("credit_amount"):
            line += f" (బాకీ ₹{inr(t['credit_amount'])}, {who})"
    elif t["kind"] == "expense":
        line = f"• ఖర్చు: {item or 'ఖర్చు'} {money}"
    elif t["kind"] == "credit_given":
        line = f"• బాకీ: {who} {money}"
    elif t["kind"] == "payment_received":
        line = f"• వసూలు: {who} నుంచి {money}"
    else:
        line = f"• సామగ్రి కొనుగోలు: {item or 'సామగ్రి'} {money}"
    if (t.get("note") or "").startswith("mismatch:"):
        computed = float(t["note"].split(":")[1])
        line += (f"\n   ⚠️ {_qty(t['quantity'])} × ₹{inr(t['unit_price'])} = ₹{inr(computed)}, "
                 f"కానీ మొత్తం {money} అని విన్నాను")
    return line


def txn_speech(t: dict) -> str:
    """The same entry as a sentence fragment for the voice reply."""
    amount, item, who = f"{round(t['amount'])} రూపాయలు", t.get("item"), t.get("counterparty") or ""
    if t["kind"] == "sale":
        s = f"{_qty(t.get('quantity'))} {item or ''} అమ్మకం {amount}".strip()
        if t.get("credit_amount"):
            s += f", అందులో {who} బాకీ {round(t['credit_amount'])} రూపాయలు"
        return s
    if t["kind"] == "expense":
        return f"{item or ''} ఖర్చు {amount}".strip()
    if t["kind"] == "credit_given":
        return f"{who} బాకీ {amount}".strip()
    if t["kind"] == "payment_received":
        return f"{who} నుంచి {amount} వసూలు".strip()
    return f"{item or 'సామగ్రి'} కొనుగోలు {amount}"


_SYMBOLS = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F•*#_`]")


def to_speech(text: str) -> str:
    """Make display text speakable: rupee sign to words, no emoji, bullets or markdown."""
    text = re.sub(r"₹\s?(\d(?:[\d,]*\d)?(?:\.\d+)?)", lambda m: m.group(1).replace(",", "") + " రూపాయలు", text)
    text = text.replace("%", " శాతం").replace("×", " ").replace("=", ", ")
    text = _SYMBOLS.sub(" ", text)
    return re.sub(r"[ \t]+", " ", text).strip()


# Profile questions: field -> (question, [(button label, value)] or None for a free answer).
YES_NO = [(YES, "yes"), (NO, "no")]
SLOTS: dict[str, tuple[str, list[tuple[str, str]] | None]] = {
    "name": ("మీ పేరు ఏమిటి?", None),
    "business": ("మీరు ఏ వ్యాపారం చేస్తున్నారు?", None),
    "town": ("మీ ఊరు, జిల్లా ఏవి?", None),
    "state": ("మీది ఏ రాష్ట్రం?",
              [("తెలంగాణ", "telangana"), ("ఆంధ్రప్రదేశ్", "andhra_pradesh"), ("వేరే రాష్ట్రం", "other")]),
    "area_type": ("మీరు ఉండేది గ్రామంలోనా, పట్టణంలోనా?", [("గ్రామం", "rural"), ("పట్టణం", "urban")]),
    "gender": ("కొన్ని పథకాలు మహిళలకు మాత్రమే ఉన్నాయి. అందుకే అడుగుతున్నాను: మీరు మహిళా, పురుషులా?",
               [("మహిళ", "female"), ("పురుషుడు", "male"), ("చెప్పను", "undisclosed")]),
    "place": ("మీ వ్యాపారం ఎక్కడ నడుస్తుంది?",
              [("ఇంట్లో", "home"), ("షాపులో", "shop"), ("వీధిలో / బండి మీద", "street")]),
    "years_in_business": ("ఈ వ్యాపారం ఎన్ని సంవత్సరాల నుంచి చేస్తున్నారు?", [("ఇంకా మొదలుపెట్టలేదు", "0")]),
    "shg_member": ("మీరు డ్వాక్రా లేదా స్వయం సహాయక సంఘంలో సభ్యులా?", YES_NO),
    "prior_loan": ("ఇంతకు ముందు ముద్ర, స్వనిధి లాంటి ప్రభుత్వ పథకం కింద లోన్ తీసుకున్నారా?",
                   [("లేదు", "none"), ("ఉంది, ఇంకా కడుతున్నాను", "active"), ("ఉంది, తీర్చేశాను", "repaid")]),
    "loan_amount": ("మీకు ఎంత లోన్ కావాలి?", None),
    "loan_purpose": ("ఆ లోన్ దేనికి వాడతారు?", None),
    "has_udyam": ("మీకు ఉద్యమ్ రిజిస్ట్రేషన్ ఉందా?", [("ఉంది", "yes"), ("లేదు", "no"), ("తెలియదు", "unknown")]),
}

# Rehearsal Room: common loan-interview topics, asked in the bank manager's voice.
REHEARSAL_INTRO = ("బ్యాంక్ రిహార్సల్ మొదలుపెడదాం. నేను బ్యాంక్ మేనేజర్‌లా ప్రశ్నలు అడుగుతాను. "
                   "మీరు నిజంగా బ్యాంకులో ఉన్నట్టే జవాబు చెప్పండి. భయం వద్దు. "
                   "ప్రతి జవాబు తర్వాత ఇంకా బాగా ఎలా చెప్పవచ్చో నేను చెప్తాను.")
REHEARSAL_QUESTIONS = [
    ("business", "నమస్కారం, కూర్చోండి. మీ వ్యాపారం గురించి చెప్పండి. ఏం చేస్తారు? ఎప్పటి నుంచి చేస్తున్నారు?"),
    ("income", "మీకు నెలకు ఎంత ఆదాయం వస్తుంది? ఖర్చులు ఎంత అవుతాయి?"),
    ("loan", "మీకు ఎంత లోన్ కావాలి? ఆ డబ్బు దేనికి వాడతారు?"),
    ("repayment", "నెలనెలా కిస్తీ ఎలా కడతారు? మీ ఆదాయం సరిపోతుందా?"),
    ("risk", "ఒక నెల వ్యాపారం సరిగ్గా నడవకపోతే కిస్తీ ఎలా కడతారు?"),
]
REHEARSAL_STOPPED = "సరే, రిహార్సల్ ఆపేశాను. ఎప్పుడైనా మళ్ళీ మొదలుపెట్టవచ్చు."
REHEARSAL_DONE = "రిహార్సల్ పూర్తయింది. చాలా బాగా ప్రయత్నించారు. మళ్ళీ ప్రాక్టీస్ చేస్తే ఇంకా ధైర్యం వస్తుంది."
REHEARSAL_FEEDBACK_FALLBACK = "జవాబు చెప్పారు, బాగుంది. బ్యాంకులో మీ పద్దులోని అంకెలు స్పష్టంగా చెప్పండి."
BTN_STOP = "⏹ ఆపు"
BTN_AGAIN = "🔁 మళ్ళీ ప్రాక్టీస్"
RATINGS = {"strong": "బాగా చెప్పారు", "okay": "పర్వాలేదు", "needs_work": "ఇంకా ప్రాక్టీస్ కావాలి"}
BETTER_ANSWER = "ఇలా చెప్పవచ్చు"

# Akka Network
AKKA_CONSENT = ("మీలాంటి వ్యాపారమే చేస్తూ ఇప్పటికే లోన్ తీసుకున్న ఒక అక్కను పరిచయం చేయగలను. "
                "అందుకోసం మీ పేరు, వ్యాపారం, ఊరు మాత్రమే ఆమెతో పంచుకుంటాను. మీకు సమ్మతమేనా?")
BTN_AKKA_YES, BTN_AKKA_NO = "అవును, పరిచయం చేయండి", "వద్దు"
AKKA_DECLINED = "సరే. మీ వివరాలు ఎవరితోనూ పంచుకోను. ఎప్పుడైనా కావాలంటే అడగండి."
AKKA_NONE = "ప్రస్తుతం మీ దగ్గరలో సరిపోయే అక్క దొరకలేదు. మీ సంఘం లీడర్‌ని అడిగి చూడండి."
AKKA_FOUND = "{name} గారు {town}లో {business} చేస్తారు. {year}లో {scheme} కింద ₹{amount} లోన్ తీసుకున్నారు."
AKKA_INTRO = ("నమస్కారం {akka} అక్కా. నా పేరు {me}. నేను {town}లో {business} చేస్తున్నాను. "
              "మీరు లోన్ తీసుకున్నారని తెలిసింది. నేనూ లోన్ కోసం ప్రయత్నిస్తున్నాను. "
              "మీ అనుభవం కొంచెం చెప్తారా?")
AKKA_QUESTIONS = ["లోన్ కోసం ఏ బ్యాంకుకు వెళ్ళారు? ఎవరిని కలిశారు?",
                  "ఏ కాగితాలు అడిగారు? ఎన్ని రోజులు పట్టింది?",
                  "కిస్తీ కట్టడంలో ఏమైనా ఇబ్బంది వచ్చిందా?"]
AKKA_ASK_HEAD = "ఆమెను ఇవి అడగండి:"
SAMPLE_NOTE = "ఇది నమూనా ప్రొఫైల్ (sample)"

# Added for the conversation flow
WELCOME_NO_NAME = ("నమస్కారం! ఇప్పుడు ఈ రోజు అమ్మకాలు, ఖర్చులు చెప్పండి. ఉదాహరణకు: "
                   "\"ఈ రోజు 5 బ్లౌజులు అమ్మాను, ఒక్కొక్కటి 150. దారం 80 రూపాయలకు కొన్నాను.\"")
PROFILE_SAVED = "సరే, రాసుకున్నాను."
NOTED_SPEECH = "అని రాసుకున్నాను."
ASK_MAKING_COST = "ఒక {name} తయారు చేయడానికి మీకు ఎంత ఖర్చవుతుంది? చెప్తే ఒక్కో దానిపై లాభం ఎంతో లెక్కిస్తాను."
NO_RECORDS_DECISION = ("ఇంకా మీ పద్దు లేదు కాబట్టి లెక్క వేయలేను. కొన్ని రోజులు అమ్మకాలు, ఖర్చులు చెప్పండి. "
                       "అప్పుడు మీ సొంత అంకెలతో చెప్తాను.")
PHOTO_UNREADABLE = "({n} లైన్లు స్పష్టంగా కనపడలేదు, అవి వదిలేశాను)"
BTN_REHEARSE = "🏦 బ్యాంక్ రిహార్సల్"
BTN_PASSPORT = "📄 పాస్‌పోర్ట్ చూడండి"
SCHEMES_HEAD = "మీకు సరిపోయే పథకాలు:"
DAYS = "రోజులు"
