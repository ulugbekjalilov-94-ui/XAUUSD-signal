import os
from datetime import datetime, timedelta, timezone
import requests
from strategy import find_all, candles

TFS = [("15min", 15, "M15"), ("1h", 60, "H1"), ("4h", 240, "H4")]


def send(text):
    requests.post(f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendMessage",
                  data={"chat_id": os.environ["CHAT_ID"], "text": text}, timeout=30).raise_for_status()


def report():
    for tf, mins, name in TFS:
        try:
            c = candles(tf, mins)
        except Exception as e:
            print(name, e); continue
        res = find_all(c)
        print(f"{name}: oxirgi {len(c)} shamda ({c[0]['t']:%m-%d} dan {c[-1]['t']:%m-%d} gacha) {len(res)} ta setup")
        for s in res[-10:]:
            print("   ", c[s["i"]]["t"], s["side"], round(s["entry"], 2), "kuchli" if s["strong"] else "")


def main():
    if os.environ.get("SEND_TEST") == "true":
        report()
        return
    now = datetime.now(timezone.utc)
    for tf, mins, name in TFS:
        try:
            c = candles(tf, mins)
        except Exception as e:
            print(name, e); continue
        if not c or now - c[-1]["end"] > timedelta(minutes=15):
            print(name, "yangi yopilgan sham yo'q"); continue
        print(name, "tekshirildi, oxirgi sham:", c[-1]["t"])
        for s in find_all(c):
            if s["i"] != len(c) - 1: continue
            icon = "🟢" if s["side"] == "BUY" else "🔴"
            star = " ⭐ kuchli" if s["strong"] else ""
            msg = (f"{icon} {s['side']} XAUUSD [{name}]{star}\nKirish: {s['entry']:.2f}\nSL: {s['sl']:.2f}\n"
                   f"TP1 (equilibrium): {s['tp1']:.2f}\nTP2 (premium/discount): {s['tp2']:.2f}")
            print(msg); send(msg)


if __name__ == "__main__":
    main()
