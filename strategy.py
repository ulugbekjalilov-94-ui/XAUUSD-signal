# Premium/Discount + sweep + higher-low setup.
# Zona mantig'i: LuxAlgo "Smart Money Concepts" (CC BY-NC-SA 4.0), faqat shaxsiy foydalanish uchun.
import os, time
from datetime import datetime, timedelta, timezone

SWING = 50          # indikatordagi swing uzunligi
SL_BUFFER = 0.5     # SL: sweep pastligidan qo'shimcha masofa, $
MIN_RANGE_ATR = 4   # diapazon kamida shuncha ATR bo'lsin (juda tor zonalarni tashlaydi)
MAX_RECLAIM = 3     # sweep'dan keyin narx necha sham ichida qaytib yopilishi kerak
MAX_BARS = 60       # setup necha shamgacha amal qiladi
MIN_RETRACE = 0.15  # pullback ko'tarilishning kamida shuncha qismini qaytarsin
MIN_RR = 1.0        # TP1 / risk kamida shuncha bo'lsin


def _mirror(c):
    return [{**x, "open": -x["open"], "close": -x["close"], "high": -x["low"], "low": -x["high"]} for x in c]


def _buys(c):
    """Buy setup'lar. Sell uchun shamlar ko'zguda aylantirilib shu funksiya ishlatiladi."""
    out, top, bottom, leg, atr, st = [], None, None, 0, None, None
    for i, x in enumerate(c):
        tr = x["high"] - x["low"] if i == 0 else max(
            x["high"] - x["low"], abs(x["high"] - c[i - 1]["close"]), abs(x["low"] - c[i - 1]["close"]))
        atr = tr if atr is None else atr + (tr - atr) / 14
        prev_bottom = bottom
        # indikatordagi trailing top/bottom
        if top is not None: top = max(top, x["high"])
        if bottom is not None: bottom = min(bottom, x["low"])
        if i >= SWING:
            p, rest, new = c[i - SWING], c[i - SWING + 1:i + 1], leg
            if p["high"] > max(y["high"] for y in rest): new = 0
            elif p["low"] < min(y["low"] for y in rest): new = 1
            if new != leg:
                if new == 1: bottom = p["low"]
                else: top = p["high"]
                leg = new
        if top is None or bottom is None:
            continue

        if st:
            st["age"] += 1
            if st["age"] > MAX_BARS:
                st = None
            elif st["phase"] == "broken":
                st["low"] = min(st["low"], x["low"])
                if x["close"] > st["level"]:
                    st.update(phase="reclaimed", hi=x["high"], hi_i=i, pb=float("inf"), pb_i=i, exited=False)
                elif i - st["i0"] >= MAX_RECLAIM:
                    st = None
            else:
                eq = (top + st["low"]) / 2
                if x["low"] <= st["low"] or x["high"] >= eq:
                    st = None   # sweep pastligi yorildi yoki narx kirishsiz equilibrium'ga yetdi
                else:
                    if x["close"] > 0.95 * st["low"] + 0.05 * top: st["exited"] = True
                    if x["high"] >= st["hi"]:
                        st.update(hi=x["high"], hi_i=i, pb=float("inf"), pb_i=i)
                    elif x["low"] < st["pb"]:
                        st.update(pb=x["low"], pb_i=i)
                    if (st["exited"] and i > st["hi_i"] and x["close"] > x["open"] and st["pb_i"] >= i - 2
                            and (st["hi"] - st["pb"]) / (st["hi"] - st["low"]) >= MIN_RETRACE):
                        entry, sl = x["close"], st["low"] - SL_BUFFER
                        tp1, tp2 = eq, 0.95 * top + 0.05 * st["low"]
                        if entry > sl and (tp1 - entry) >= MIN_RR * (entry - sl):
                            strong = x["low"] < c[i - 1]["low"] and x["close"] > c[i - 1]["high"]
                            out.append(dict(i=i, side="BUY", entry=entry, sl=sl, tp1=tp1, tp2=tp2, strong=strong))
                        st = None

        if st is None and prev_bottom is not None and x["low"] < prev_bottom \
                and (top - prev_bottom) >= MIN_RANGE_ATR * atr:
            st = dict(phase="broken", level=prev_bottom, low=x["low"], i0=i, age=0)
            if x["close"] > prev_bottom:
                st.update(phase="reclaimed", hi=x["high"], hi_i=i, pb=float("inf"), pb_i=i, exited=False)
    return out


def find_all(c):
    res = _buys(c)
    for s in _buys(_mirror(c)):
        for k in ("entry", "sl", "tp1", "tp2"): s[k] = -s[k]
        s["side"] = "SELL"
        res.append(s)
    return sorted(res, key=lambda s: s["i"])


def _rows(tf, size, end=None):
    import requests
    p = {"symbol": "XAU/USD", "interval": tf, "outputsize": size, "timezone": "UTC",
         "apikey": os.environ["TWELVE_API_KEY"]}
    if end: p["end_date"] = end
    r = requests.get("https://api.twelvedata.com/time_series", params=p, timeout=60).json()
    if "values" not in r:
        raise RuntimeError(f"Ma'lumot xatosi: {r.get('message')}")
    return r["values"]  # eng yangisi birinchi


def _convert(rows, minutes):
    now, seen, out = datetime.now(timezone.utc), set(), []
    for v in reversed(rows):
        if v["datetime"] in seen: continue
        seen.add(v["datetime"])
        t = datetime.fromisoformat(v["datetime"]).replace(tzinfo=timezone.utc)
        end = t + timedelta(minutes=minutes)
        if end <= now:  # faqat yopilgan shamlar
            out.append({"t": t, "end": end, **{k: float(v[k]) for k in ("open", "high", "low", "close")}})
    return out


def candles(tf, minutes, size=1000):
    return _convert(_rows(tf, size), minutes)


def history(tf, minutes, want):
    rows, end = [], None
    while len(rows) < want:
        vals = _rows(tf, 5000, end)
        rows += vals
        if len(vals) < 5000: break
        end = vals[-1]["datetime"]
        time.sleep(10)  # bepul tarif daqiqalik limiti
    return _convert(rows, minutes)
