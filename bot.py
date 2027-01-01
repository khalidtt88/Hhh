import json, os, urllib.request

def get_candles():
    url = "https://query1.finance.yahoo.com/v8/finance/chart/GC=F?interval=15m&range=5d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = json.load(urllib.request.urlopen(req))
    result = data["chart"]["result"][0]
    closes = result["indicators"]["quote"][0]["close"]
    return [c for c in closes if c is not None]

def ema(values, period):
    k = 2 / (period + 1)
    result = values[0]
    for value in values[1:]:
        result = value * k + result * (1 - k)
    return result

def ask_gemini(price, ema50, ema200, signal):
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        return "Gemini: الساروت ما وصلش للبوت"
    prompt = (
        f"حلل الذهب باختصار بالدارجة المغربية في 3 أسطر: "
        f"الثمن {price:.2f}، EMA50 هو {ema50:.2f}، EMA200 هو {ema200:.2f}، "
        f"والإشارة هي {signal}. قول واش الاتجاه صاعد ولا هابط ولا مخلط، بلا ما تعطي أمر شراء أو بيع."
    )
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    req = urllib.request.Request(url, data=body, headers={
        "Content-Type": "application/json",
        "x-goog-api-key": key,
    })
    try:
        data = json.load(urllib.request.urlopen(req))
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        return f"Gemini error: {e}"

closes = get_candles()
price = closes[-1]
ema50 = ema(closes[-100:], 50)
ema200 = ema(closes, 200)

if price > ema50 > ema200:
    signal = "BUY WATCH"
elif price < ema50 < ema200:
    signal = "SELL WATCH"
else:
    signal = "WAIT"

print(f"Gold price: {price:.2f}")
print(f"EMA50: {ema50:.2f}")
print(f"EMA200: {ema200:.2f}")
print(f"Signal: {signal}")
print(ask_gemini(price, ema50, ema200, signal))
