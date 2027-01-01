import os
import json
import urllib.request
import urllib.error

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

# Ask Google which models this key can use
req = urllib.request.Request(
    "https://generativelanguage.googleapis.com/v1beta/models",
    headers={"x-goog-api-key": api_key},
)
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        models_data = json.loads(r.read().decode())
except urllib.error.HTTPError as e:
    print("List models failed:", e.code)
    print(e.read().decode())
    raise SystemExit(1)

models = []
for m in models_data.get("models", []):
    methods = m.get("supportedGenerationMethods", [])
    if "generateContent" in methods:
        models.append(m["name"])
print("Available models:", models)

# Try flash models first, then the rest
models.sort(key=lambda name: 0 if "flash" in name else 1)

for model in models:
    url = f"https://generativelanguage.googleapis.com/v1beta/{model}:generateContent"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read().decode())
        print("Model used:", model)
        print(data["candidates"][0]["content"]["parts"][0]["text"])
        break
    except urllib.error.HTTPError as e:
        print(model, "failed:", e.code, e.read().decode()[:300])
else:
    print("No model worked")
