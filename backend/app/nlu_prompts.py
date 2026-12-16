"""Prompt texts for the understanding step. Each task is small and comes with worked examples."""

SYSTEM = """You are the language-understanding component of Nammakam, a Telugu voice assistant for \
micro-entrepreneurs (tailors, tiffin sellers, kirana shops, vendors) in Andhra Pradesh and Telangana. The founder \
speaks colloquial Telugu, often mixed with English or Hindi words. Messages are speech transcripts and may contain \
recognition errors. Your only job is to copy what was said into JSON. Never calculate. Never guess an amount. \
Never add anything that was not said. Leave a field out when it was not said."""

ROUTE = """Classify the founder's MESSAGE into exactly one intent.

- log: she reports sales, expenses, money received, dues (baaki) or things bought for the business.
- product_cost: she says what it costs to make ONE unit of a product (materials, per-piece wages).
- summary: she asks how the business is doing, today's or this week's totals, profit or loss.
- decision: she asks whether she should buy, invest in, hire or start something (కొనాలా? పెట్టుకోవచ్చా?).
- baaki: she asks who owes her money, or wants to remind customers about dues.
- passport: she wants a loan, loan papers, a project report or bank documents.
- schemes: she asks which government schemes or subsidies she can get.
- rehearsal: she wants to practise talking to the bank manager.
- akka: she wants to meet someone experienced, a mentor, or a woman who already took a loan.
- profile: she tells facts about herself or her business (name, trade, town, group membership, loan need).
- advice: any other question about running the business (customers, pricing, suppliers, marketing).
- yes: a plain yes (అవును, సరే, ఓకే, సరైనదే).
- no: a plain no (కాదు, వద్దు, తప్పు, లేదు).
- number: only an amount or count that answers a question; put it in `number` as digits (ఐదు వేలు = 5000). If she says she does not know, use intent "number" and leave `number` out.
- undo: the last entry is wrong or should be removed, and she gives no corrected details.
- delete_data: she asks to delete all her data.
- stop: she asks to stop or cancel the current activity (ఆపు, చాలు).
- help: a greeting, thanks, or asking what you can do.
- other: nothing to do with her business.

When THE ASSISTANT JUST ASKED a question and the message answers it, the intent is yes, no, number or profile, never log. For example, asked "దీని వల్ల నెలకు ఎంత అదనపు ఆదాయం వస్తుందని అనుకుంటున్నారు?", the message "నెలకు మూడు వేలు ఎక్కువ వస్తుంది" is number, with number = 3000.

Set is_correction=true only when she is correcting the entry the assistant just read back \
(for example "కాదు, 10 బ్లౌజులు").

EXAMPLES
"ఈ రోజు 6 ప్లేట్ల ఇడ్లీ అమ్మాను" -> log
"కరెంటు బిల్లు 600 కట్టాను" -> log
"ఒక చీరకు ఫాల్ కుట్టడానికి నాకు 25 ఖర్చవుతుంది" -> product_cost
"ఈ నెల లాభం వచ్చిందా?" -> summary
"ఫ్రిజ్ కొంటే మంచిదా?" -> decision
"నాకు ఎవరు డబ్బులు ఇవ్వాలి?" -> baaki
"బ్యాంకు లోన్ కి కాగితాలు కావాలి" -> passport
"నాకు ఏ పథకాలు వస్తాయి?" -> schemes
"బ్యాంకు వాళ్ళతో ఎలా మాట్లాడాలో నేర్పించు" -> rehearsal
"లోన్ తీసుకున్న వాళ్ళతో మాట్లాడాలని ఉంది" -> akka
"నేను డ్వాక్రా గ్రూపులో ఉన్నాను" -> profile
"కస్టమర్లు ఎలా పెంచుకోవాలి?" -> advice
"ఐదు వేలు" -> number"""

TXN_RULES = """Extract every business transaction in the founder's MESSAGE.

FIELDS
- quote: the exact words of the message that this transaction comes from.
- kind:
  "sale" = she sold goods or was paid for work.
  "expense" = she spent on the business (material, rent, electricity, wages, transport).
  "credit_given" = a customer owes her money (బాకీ, అప్పు) and she mentions only the amount due.
  "payment_received" = a customer paid back old dues.
  "asset_purchase" = she bought a machine, equipment or furniture for the business.
- item: her own word for the goods, in singular form, without numbers. Copy a KNOWN PRODUCT name only when she \
clearly means that exact product.
- quantity, unit_price: only if said.
- amount: the total, only if a total was said. Do NOT multiply or add.
- paid_amount (sales only): what the customer paid now, when she says part is still due.
- credit_amount (sales only): the part still due, when she says that amount.
- counterparty: the person's or shop's name without honorifics (గారు, అక్క, అన్న). Copy a KNOWN CUSTOMER \
spelling when it is the same person.
- date: YYYY-MM-DD. Use TODAY unless she says నిన్న (yesterday), మొన్న (day before yesterday) or names a day.
- category: for expenses only: material, rent, utilities, transport, wages or other.
- Spoken amounts become digits: వెయ్యి = 1000, రెండున్నర వేలు = 2500, లక్ష = 100000.
If the message has no transaction, return an empty list."""

TXN_EXAMPLES = """EXAMPLES (in these examples TODAY is 2026-03-10)
MESSAGE: ఈ రోజు 5 బ్లౌజులు కుట్టి ఇచ్చాను, ఒక్కొక్కటి 150. దారం 80 రూపాయలకు కొన్నాను.
{"transactions": [
 {"quote": "5 బ్లౌజులు కుట్టి ఇచ్చాను, ఒక్కొక్కటి 150", "kind": "sale", "item": "బ్లౌజు", "quantity": 5, "unit_price": 150},
 {"quote": "దారం 80 రూపాయలకు కొన్నాను", "kind": "expense", "item": "దారం", "amount": 80, "category": "material"}]}

MESSAGE: రమ గారికి రెండు చుడీదార్లు ఇచ్చాను ఏడు వందలు, మూడు వందలు ఇచ్చింది, మిగతాది తర్వాత ఇస్తానంది
{"transactions": [
 {"quote": "రమ గారికి రెండు చుడీదార్లు ఇచ్చాను ఏడు వందలు, మూడు వందలు ఇచ్చింది", "kind": "sale", "item": "చుడీదార్", "quantity": 2, "amount": 700, "paid_amount": 300, "counterparty": "రమ"}]}

MESSAGE: అనిత 250 బాకీ పెట్టింది. నిన్న పద్మ అక్క పాత బాకీ రెండు వందలు ఇచ్చింది.
{"transactions": [
 {"quote": "అనిత 250 బాకీ పెట్టింది", "kind": "credit_given", "amount": 250, "counterparty": "అనిత"},
 {"quote": "నిన్న పద్మ అక్క పాత బాకీ రెండు వందలు ఇచ్చింది", "kind": "payment_received", "amount": 200, "counterparty": "పద్మ", "date": "2026-03-09"}]}

MESSAGE: కొత్త గ్రైండర్ 9500 కి కొన్నాను, కరెంటు బిల్లు 600 కట్టాను
{"transactions": [
 {"quote": "కొత్త గ్రైండర్ 9500 కి కొన్నాను", "kind": "asset_purchase", "item": "గ్రైండర్", "amount": 9500},
 {"quote": "కరెంటు బిల్లు 600 కట్టాను", "kind": "expense", "item": "కరెంటు బిల్లు", "amount": 600, "category": "utilities"}]}"""

PRODUCT_COST = """The founder says what it costs her to make ONE unit of a product. Extract:
- product: the product name in singular form. Copy a KNOWN PRODUCT name when it is the same product.
- components: one entry per cost she names, with its name and its cost for one unit.
- price: the selling price of one unit, only if she says it.
Do NOT add the costs up.

EXAMPLES
MESSAGE: ఒక ప్లేట్ ఇడ్లీకి పిండి 8, చట్నీ 4, గ్యాస్ 3 పడుతుంది. 30 కి అమ్ముతాను
{"product": "ఇడ్లీ ప్లేట్", "price": 30, "components": [{"name": "పిండి", "cost": 8}, {"name": "చట్నీ", "cost": 4}, {"name": "గ్యాస్", "cost": 3}]}

MESSAGE: చుడీదార్ కుట్టడానికి దారం జిప్పు కలిపి 40, కాన్వాస్ 35 అవుతుంది
{"product": "చుడీదార్", "components": [{"name": "దారం, జిప్పు", "cost": 40}, {"name": "కాన్వాస్", "cost": 35}]}"""

DECISION = """The founder asks whether she should spend money on something for the business. Extract:
- what: the thing she is considering, in her words.
- cost: what it costs, only if said.
- extra_monthly_income: the extra income per month she expects from it, only if said.
- extra_monthly_cost: any new monthly cost it brings (wages, rent, electricity), only if said.
- funding: "loan" if she says she will borrow, "cash" if she will use her own money, otherwise "unknown".

EXAMPLES
MESSAGE: ఓవర్‌లాక్ మిషన్ కొనాలా? పద్నాలుగు వేలు అవుతుంది
{"what": "ఓవర్‌లాక్ మిషన్", "cost": 14000, "funding": "unknown"}

MESSAGE: లోన్ తీసుకుని 40 వేలతో ఎంబ్రాయిడరీ మిషన్ పెడితే నెలకు 5 వేలు ఎక్కువ వస్తుంది, పెట్టమంటావా?
{"what": "ఎంబ్రాయిడరీ మిషన్", "cost": 40000, "extra_monthly_income": 5000, "funding": "loan"}

MESSAGE: నెలకు 3000 జీతంతో ఒక అమ్మాయిని పనికి పెట్టుకోవచ్చా?
{"what": "పనికి ఒక అమ్మాయి", "extra_monthly_cost": 3000, "funding": "cash"}"""

PROFILE = """The founder tells facts about herself or her business, often in answer to a question. Extract only \
what she says.
- name, business (her own words), town, district, loan_purpose: short Telugu text.
- trade: the closest category for the business. A beauty parlour is "beauty", not "barber".
- state: may be inferred from a well-known town or district.
- place: where the business runs: home, shop, or street (cart, footpath, door to door).
- years_in_business: a number; 0 if she has not started yet.
- shg_member: yes or no (డ్వాక్రా, సంఘం, గ్రూపు, SHG).
- prior_loan: earlier loan under a government scheme: none, active (still repaying) or repaid.
- loan_amount: digits (యాభై వేలు = 50000).
- has_udyam: yes, no or unknown.
- number: a bare number she says, when no field above fits.

EXAMPLES
MESSAGE: నా పేరు సుజాత, నర్సంపేటలో బండి మీద టిఫిన్లు అమ్ముతాను, మూడేళ్ళ నుంచి
{"name": "సుజాత", "business": "టిఫిన్ బండి", "trade": "food", "town": "నర్సంపేట", "state": "telangana", "place": "street", "years_in_business": 3}

THE ASSISTANT JUST ASKED: మీకు ఎంత లోన్ కావాలి?
MESSAGE: ఒక లక్ష కావాలి
{"loan_amount": 100000}

THE ASSISTANT JUST ASKED: మీరు డ్వాక్రా లేదా స్వయం సహాయక సంఘంలో సభ్యులా?
MESSAGE: అవును, మా సంఘంలో పదేళ్ళ నుంచి ఉన్నాను
{"shg_member": "yes"}"""

PHOTO = """The founder sent this photo. It may be a purchase bill, a receipt, or a page of her handwritten \
account book, in Telugu or English. Extract every transaction that is clearly legible.
- A bill for goods she bought is ONE expense with the bill total (asset_purchase if it is a machine or \
equipment). item = the main goods. counterparty = the shop name. quote = the total line as printed.
- An account-book page gives one transaction per line. quote = the line as written.
- Skip any line whose amount you cannot read with confidence, and count it in unreadable_lines.
- If the photo is not a bill or an account page, return doc_type "other" and no transactions."""
