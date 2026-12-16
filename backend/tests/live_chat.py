"""Manual end-to-end walk-through against a RUNNING server and the real AI services (not part of pytest).

Run:  python -m tests.live_chat [path-to-a-telugu-voice-note]      (server on http://localhost:8787)
"""
import json
import sys
import time

import httpx

sys.stdout.reconfigure(encoding="utf-8")
API = httpx.Client(base_url="http://localhost:8787", timeout=180)
PAUSE = 4  # seconds between steps, to stay under free-tier rate limits


def show(body: dict, started: float) -> list[dict]:
    if body["user_message"]["kind"] == "audio":
        print(f"   heard: {body['user_message']['text']}")
    for m in body["bot_messages"]:
        who = "MANAGER" if m["persona"] == "manager" else "NAMMAKAM"
        print(f"   {who} ({time.time() - started:.1f}s): {m['text']}")
        for b in m["buttons"]:
            print(f"      [{b['label']}] -> {b['action']}")
        for c in m["cards"]:
            print(f"      card: {json.dumps(c, ensure_ascii=False)[:420]}")
    time.sleep(PAUSE)
    return body["bot_messages"]


def say(uid: str, text: str, action: str | None = None) -> list[dict]:
    print(f"\n> {text}" + (f"  ({action})" if action else ""))
    t0 = time.time()
    return show(API.post(f"/api/users/{uid}/messages", data={"text": text, **({"action": action} if action else {})}).json(), t0)


def voice(uid: str, path: str) -> list[dict]:
    print(f"\n> [voice note {path}]")
    t0 = time.time()
    with open(path, "rb") as f:
        return show(API.post(f"/api/users/{uid}/messages", files={"file": ("note.mp3", f, "audio/mpeg")}).json(), t0)


def main() -> None:
    created = API.post("/api/users").json()
    uid = created["user_id"]
    print("NAMMAKAM:", created["messages"][0]["text"])
    say(uid, "నా పేరు లక్ష్మి, సిద్దిపేటలో ఇంట్లోనే టైలరింగ్ చేస్తాను, ఆరు సంవత్సరాల నుంచి")
    if len(sys.argv) > 1:
        bot = voice(uid, sys.argv[1])
    else:
        bot = say(uid, "ఈ రోజు 12 బ్లౌజులు అమ్మాను, ఒక్కొక్కటి 250. 300 రూపాయలకు దారం కొన్నాను. సరోజ గారు 400 బాకీ పెట్టారు")
    if bot[0]["buttons"]:
        confirmed = say(uid, "✅ సరే", bot[0]["buttons"][0]["action"])
        t0 = time.time()
        audio = API.get(confirmed[0]["audio_url"])
        print(f"   reply audio: HTTP {audio.status_code}, {len(audio.content)} bytes, {time.time() - t0:.1f}s")
    say(uid, "ఒక బ్లౌజుకి లైనింగ్ గుడ్డ 110, దారం హుక్స్ 24, హెల్పర్ కూలీ 120 అవుతుంది")

    print("\n--- loading sample data ---")
    API.post(f"/api/users/{uid}/demo")
    say(uid, "ఈ వారం వ్యాపారం ఎలా ఉంది?")
    say(uid, "రెండో కుట్టు మిషన్ కొనాలా? 22 వేలు అవుతుంది")
    say(uid, "నెలకు నాలుగు వేలు ఎక్కువ వస్తుంది")
    say(uid, "💰 బాకీలు", "menu:baaki")
    say(uid, "🏛 పథకాలు", "menu:schemes")
    say(uid, "📄 పాస్‌పోర్ట్", "menu:passport")
    doc = API.get(f"/api/users/{uid}/passport").json()
    print("\n   narrative by:", doc["narrative"]["generated_by"])
    for key in ("english", "business_overview", "products_and_customers", "purpose_of_loan", "repayment_capacity"):
        print(f"   {key}: {doc['narrative'].get(key)}")
    say(uid, "🏦 రిహార్సల్", "menu:rehearsal")
    say(uid, "నేను ఆరు సంవత్సరాల నుంచి ఇంట్లో టైలరింగ్ చేస్తున్నాను. బ్లౌజులు, చుడీదార్లు కుడతాను.")
    say(uid, "నెలకు ఇరవై వేలు వస్తుంది")
    say(uid, "⏹ ఆపు", "rehearsal:stop")
    say(uid, "🤝 అక్క", "menu:akka")
    say(uid, "అవును, పరిచయం చేయండి", "akka:yes")
    print("\n   guard events:", API.get(f"/api/users/{uid}/overview").json()["guard"])


if __name__ == "__main__":
    main()
