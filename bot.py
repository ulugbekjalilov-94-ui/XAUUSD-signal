import os, json
from datetime import datetime, timedelta, timezone
import requests
from strategy import find_all, candles

# (API interval, daqiqa, nomi, signal maksimal kechikishi daqiqada)
TFS = [("15min", 15, "M15", 60), ("1h", 60, "H1", 180), ("4h", 240, "H4", 480)]
STATE = "signals_sent.json"
TASHKENT = timezone(timedelta(hours=5))


def send(text):
    requests.post(f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendMessage",
                  data={"chat_id": os.environ["CHAT_ID"], "text": text}, timeout=30).raise_for_status()


def load():
    try:
        return json.load(open(STATE))
    except Exception:
        return []


def report():
    for tf, mins, name, _ in TFS:
        try:
            c = candles(tf, mins)
        except Exception as e:
            print(name, e); continue
        res = find_all(c)
        print(f"{name}: oxirgi {len(c)} shamda {len(res)} ta setup")
        for s in res[-10:]:
            print("   ", c[s["i"]]["t"], s["side"], round(s["entry"], 2), "kuchli" if s["strong"] else "")


def main():
    if os.environ.get("SEND_TEST") == "true":
        return report()
    now, sent, changed = datetime.now(timezone.utc), load(), False
    for tf, mins, name, max_late in TFS:
        try:
            c = candles(tf, mins)
        except Exception as e:
            print(name, e); continue
        if not c:
            continue
        print(name, "tekshirildi, oxirgi yopilgan sham:", c[-1]["t"])
        for s in find_all(c):
            x = c[s["i"]]
            late = int((now - x["end"]).total_seconds() / 60)
            key = f"{name}|{x['t']:%Y%m%d%H%M}|{s['side']}"
            if late > max_late or key in sent:
                continue
            icon = "🟢" if s["side"] == "BUY" else "🔴"
            star = " ⭐ kuchli" if s["strong"] else ""
            msg = (f"{icon} {s['side']} XAUUSD [{name}]{star}\nKirish: {s['entry']:.2f}\nSL: {s['sl']:.2f}\n"
                   f"TP1 (equilibrium): {s['tp1']:.2f}\nTP2 (premium/discount): {s['tp2']:.2f}\n"
                   f"Sham yopildi: {x['end'].astimezone(TASHKENT):%H:%M} (Toshkent), {late} daqiqa oldin")
            try:
                send(msg)
            except Exception as e:
                print("Telegram xatosi:", e); continue
            print(msg)
            sent.append(key); changed = True
    if changed:
        json.dump(sent[-300:], open(STATE, "w"))


if __name__ == "__main__":
    main()
