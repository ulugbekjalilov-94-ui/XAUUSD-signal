from collections import defaultdict
import strategy
from strategy import find_all, history

MAX_HOLD = 300   # setup'dan keyin maksimal kuzatiladigan sham
SPREAD = 0.3     # taxminiy spread, $
TFS = [("15min", 15, 12000, "M15"), ("1h", 60, 5000, "H1"), ("4h", 240, 5000, "H4")]


def outcome(c, s, target):
    buy = s["side"] == "BUY"
    for j in range(s["i"] + 1, min(len(c), s["i"] + 1 + MAX_HOLD)):
        x = c[j]
        if (x["low"] <= s["sl"]) if buy else (x["high"] >= s["sl"]): return "SL"  # bir shamda ikkalasi bo'lsa SL deb olinadi
        if (x["high"] >= target) if buy else (x["low"] <= target): return "TP"
    return "OPEN"


def r_value(s, target, res):
    risk = abs(s["entry"] - s["sl"])
    return (-1 if res == "SL" else abs(target - s["entry"]) / risk) - SPREAD / risk


def report(title, rows):
    if not rows: return print(f"{title}: setup yo'q")
    line = f"{title}: {len(rows)} ta"
    for k in ("tp1", "tp2"):
        res = [(r, s) for s, rr in rows for r in [rr[k]]]
        w = sum(1 for r, _ in res if r == "TP"); l = sum(1 for r, _ in res if r == "SL"); o = len(res) - w - l
        tot = sum(r_value(s, s[k], r) for r, s in res if r != "OPEN")
        wr = f"{100 * w / (w + l):.0f}%" if w + l else "-"
        line += f" | {k.upper()}: {w} yutuq, {l} SL, {o} ochiq, yutuq {wr}, jami {tot:+.1f}R"
    print(line)


for tf, mins, want, name in TFS:
    try:
        c = history(tf, mins, want)
    except Exception as e:
        print(name, e); continue
    print(f"\n=== {name}: {len(c)} sham, {c[0]['t']:%Y-%m-%d} dan {c[-1]['t']:%Y-%m-%d} gacha ===")
    for retrace in (0.0, 0.15, 0.3):   # pullback chuqurligi sezgirligi
        strategy.MIN_RETRACE = retrace
        print(f"-- MIN_RETRACE={retrace}")
        groups = defaultdict(list)
        for s in find_all(c):
            rr = {k: outcome(c, s, s[k]) for k in ("tp1", "tp2")}
            for g in ("hammasi", s["side"], "kuchli" if s["strong"] else "oddiy"):
                groups[g].append((s, rr))
        for g in ("hammasi", "BUY", "SELL", "kuchli", "oddiy"):
            report(f"  {g}", groups[g])
