import os, json, urllib.request

GEMINI_KEY = os.environ.get("GEMINI_API_KEY") or os.environ.get("GEMINI_KEY")
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN") or os.environ.get("TELEGRAM_TOKEN") or os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID") or os.environ.get("CHAT_ID")

def get_json(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

# 1) جلب أسعار الذهب GLD
url = "https://query1.finance.yahoo.com/v8/finance/chart/GLD?interval=15m&range=5d"
data = get_json(url)
result = data["chart"]["result"][0]
q = result["indicators"]["quote"][0]
candles = []
for i in range(len(q["close"])):
    if q["close"][i] is not None:
        candles.append({
            "open": round(q["open"][i], 2),
            "high": round(q["high"][i], 2),
            "low": round(q["low"][i], 2),
            "close": round(q["close"][i], 2),
        })
candles = candles[-30:]
last_price = candles[-1]["close"]

# 2) تحليل Gemini بالعربية
prompt = f"""أنت محلل تداول ذهب. حلل هذه الشموع (15 دقيقة) لرمز GLD:
{json.dumps(candles)}

أجب بالعربية فقط (دارجة مغربية بسيطة)، وبهذا الشكل بالضبط:
🥇 الذهب GLD
💰 السعر الأخير: {last_price}
📈 الاتجاه: (صاعد / هابط / عرضي) مع شرح قصير
🎯 القرار: (شراء / بيع / تسنى)
📝 علاش: شرح في سطرين أو ثلاثة

لا تكتب أي كلمة بالإنجليزية."""

payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
answer = None
for model in ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-2.5-flash"]:
    try:
        res = get_json(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_KEY}",
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        answer = res["candidates"][0]["content"]["parts"][0]["text"]
        break
    except Exception as e:
        print(model, "failed:", e)

if not answer:
    answer = f"🥇 الذهب GLD\n💰 السعر الأخير: {last_price}\n⚠️ التحليل ما خدمش هاد المرة"

# 3) الإرسال لTelegram
tg_payload = json.dumps({"chat_id": CHAT_ID, "text": answer}).encode()
get_json(
    f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
    data=tg_payload,
    headers={"Content-Type": "application/json"},
)
print("Sent:", answer)
