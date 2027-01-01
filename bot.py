import os
import json
import urllib.request
import urllib.error
import urllib.parse

def get_candles():
    headers = {"User-Agent": "Mozilla/5.0"}
    for symbol in ["GC=F", "GLD"]:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=15m&range=5d"
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=20) as r:
                data = json.loads(r.read().decode())
            result = data["chart"]["result"][0]
            quote = result["indicators"]["quote"][0]
            closes = [c for c in quote.get("close", []) if c is not None]
            if len(closes) >= 30:
                print("Symbol used:", symbol)
                return closes
            print(symbol, "gave only", len(closes), "closes")
        except Exception as e:
            print(symbol, "failed:", e)
    raise RuntimeError("No gold prices from Yahoo")

closes = get_candles()
print("Last close:", closes[-1])

api_key = os.environ["GEMINI_API_KEY"]
prompt = (
    "You are a gold trading analyst. "
    f"Here are the last 30 closing prices of gold (15m): {closes[-30:]}. "
    "Reply briefly: trend, BUY or SELL or WAIT, and why."
)

req = urllib.request.Request(
    "https://generativelanguage.googleapis.com/v1beta/models",
    headers={"x-goog-api-key": api_key},
)
with urllib.request.urlopen(req, timeout=30) as r:
    models_data = json.loads(r.read().decode())

bad = ["tts", "image", "audio", "embedding", "live", "veo", "imagen"]
models = []
for m in models_data.get("models", []):
    name = m["name"]
    if "generateContent" not in m.get("supportedGenerationMethods", []):
        continue
    if any(b in name for b in bad):
        continue
    models.append(name)

def rank(name):
    if name.endswith("gemini-2.5-flash"):
        return 0
    if "flash" in name and "preview" not in name:
        return 1
    if "flash" in name:
        return 2
    return 3

models.sort(key=rank)
print("Models to try:", models[:5])

answer = None
for model in models:
    url = f"https://generativelanguage.googleapis.com/v1beta/{model}:generateContent"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode())
        print("Model used:", model)
        answer = data["candidates"][0]["content"]["parts"][0]["text"]
        break
    except Exception as e:
        print(model, "failed:", e)

print(answer)

token = os.environ["TELEGRAM_TOKEN"]
req = urllib.request.Request(f"https://api.telegram.org/bot{token}/getUpdates")
with urllib.request.urlopen(req, timeout=30) as r:
    updates = json.loads(r.read().decode())

chat_id = None
for u in updates.get("result", []):
    if "message" in u:
        chat_id = u["message"]["chat"]["id"]

if chat_id is None:
    print("No Telegram chat found. Send a message to the bot first.")
else:
    text = f"Gold last close: {closes[-1]}\n\n{answer}"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage", data=data
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        print("Telegram:", r.read().decode()[:200])
