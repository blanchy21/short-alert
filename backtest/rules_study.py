#!/usr/bin/env python3
"""Rules study (9 Dec 2026): the live entry rules with different exits and entry brakes. Read-only.

Usage: python backtest/rules_study.py [--refresh] [--days N]
Tests Grokbot's suggestions (24h no re-short after a stop, max 2 open, no entries after 2 stops in a Dublin day),
the old take-profits (before 1 Dec), max 1 open and higher score floors, and reports each over the whole period and
the last 30 and 14 days, so a recent change in the market shows up.
"""
import os
import sys
import time
import subprocess
import importlib.util
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
sys.path.insert(0, HERE)
import backtest as bt  # noqa: E402
import short_alert as sa  # noqa: E402
from moon_dump_monitor import score_short_readiness  # noqa: E402

# The take-profits used before 1 Dec 2026 (TP1 >= 0.75x the ATR stop, before the stop was widened to the peak)
_old_src = subprocess.run(["git", "-C", REPO, "show", "17662808^:short_alert.py"], capture_output=True, text=True).stdout
_spec = importlib.util.spec_from_loader("old_sa", loader=None)
old_sa = importlib.util.module_from_spec(_spec)
old_sa.__file__ = os.path.join(REPO, "short_alert.py")
exec(compile(_old_src, "old_sa.py", "exec"), old_sa.__dict__)

HOUR = bt.HOUR
FEE = bt.FEE_ROUND_TRIP
refresh = "--refresh" in sys.argv
days = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 130

DEF = dict(levels="new", max_open=3, cooldown_h=0, day_brake=0, min_score=sa.MIN_SCORE, hold=24)
VARIANTS = {
    "Live now (new targets, max 3)":            {},
    "Grokbot: 24h no re-short after a stop":    dict(cooldown_h=24),
    "Grokbot: max 2 open":                      dict(max_open=2),
    "Grokbot: stop for the day after 2 stops":  dict(day_brake=2),
    "Grokbot: all three":                       dict(cooldown_h=24, max_open=2, day_brake=2),
    "Old targets (before 1 Dec), max 3":        dict(levels="old"),
    "Max 1 open":                               dict(max_open=1),
    "Max 1 open + old targets":                 dict(levels="old", max_open=1),
    "Score 60+":                                dict(min_score=60),
    "Score 60+ and max 1":                      dict(min_score=60, max_open=1),
    "Stop for the day after 1 stop":            dict(day_brake=1),
}
MEMO = {}
TRADES_OUT = {}


def setup(win, key, v):
    if key not in MEMO:
        sd = score_short_readiness(win, 0.0)
        ok = not (sd["bounce_risk"] == "CRITICAL" or sd["hours_since_peak"] < sa.MIN_HOURS_SINCE_PEAK
                  or sd["drop_from_peak"] > sa.MAX_DROP_FROM_PEAK)
        MEMO[key] = (sd, ok, {})
    sd, ok, lv = MEMO[key]
    if not ok or sd["score"] < v["min_score"]:
        return None
    if v["levels"] not in lv:
        mod = old_sa if v["levels"] == "old" else sa
        lv[v["levels"]] = mod.trade_levels(win, sd["peak_price"])
    t = dict(lv[v["levels"]])
    if t["tp1"] >= t["entry"] or t["stop"] <= t["entry"]:
        return None
    t["R"] = t["stop"] - t["entry"]
    t["score"] = sd["score"]
    return t


def follow(t, after, v):
    """Live paper-mode path: stop first in each candle, half at TP1, rest at TP2, break-even after TP1, 24h exit."""
    entry, stop0, tp1, tp2, R = t["entry"], t["stop"], t["tp1"], t["tp2"], t["R"]
    be = entry * (1 - sa.BREAKEVEN_PCT / 100)
    hold = v["hold"]
    if len(after) < hold:
        return None
    f = sa.TP1_CLOSE_FRACTION
    hit1, stop, exit_px, why, held = False, stop0, None, None, 0
    for c in after[:hold]:
        held += 1
        h, lo, cl = float(c["h"]), float(c["l"]), float(c["c"])
        if h >= stop:
            exit_px, why = stop, ("TP1 + BE" if hit1 else "STOP")
            break
        if not hit1 and lo <= tp1:
            hit1 = True
        if hit1 and lo <= tp2:
            exit_px, why = tp2, "TP1 + TP2"
            break
        if hit1 and stop >= stop0 and cl < be * (1 - sa.BREAKEVEN_MARGIN_PCT / 100):
            stop = be
    if exit_px is None:
        exit_px, why = float(after[hold - 1]["c"]), "24h"
    gain = (f * (entry - tp1) + (1 - f) * (entry - exit_px)) if hit1 else (entry - exit_px)
    return dict(r=(gain - FEE * entry) / R, held=held, why=why, stopped=(why == "STOP"))


def main():
    end_ms = (int(time.time() * 1000) // HOUR) * HOUR
    start_ms = end_ms - (days * 24 + bt.WINDOW + 48) * HOUR
    universe = bt.post({"type": "metaAndAssetCtxs"})[0]["universe"]
    coins = [m["name"] for m in universe if not m.get("isDelisted") and m["name"] not in sa.EXCLUDED_COINS]
    btc = bt.candles("BTC", start_ms, end_ms, refresh)
    btc_idx = {int(c["t"]): i for i, c in enumerate(btc)}
    data = {}
    for n, coin in enumerate(coins, 1):
        cs = bt.candles(coin, start_ms, end_ms, refresh)
        if len(cs) >= bt.WINDOW + 48:
            data[coin] = cs
        if n % 50 == 0:
            print(f"  {n}/{len(coins)}", flush=True)
    first = end_ms - days * 24 * HOUR
    scans = []
    for coin, cs in data.items():
        for i in range(bt.WINDOW - 1, len(cs)):
            t = int(cs[i]["t"])
            if t < first:
                continue
            o24 = float(cs[i - 23]["o"])
            if o24 <= 0 or (float(cs[i]["c"]) / o24 - 1) * 100 < sa.MIN_PUMP_PCT:
                continue
            if sum(float(c["v"]) * float(c["c"]) for c in cs[i - 23:i + 1]) < sa.MIN_VOLUME_USD:
                continue
            scans.append((t, coin, i))
    scans.sort()
    out = {}
    for name, ch in VARIANTS.items():
        v = {**DEF, **ch}
        open_until, traded, trades, stops = [], set(), [], []   # stops: (exit_ms, coin, dublin day)
        for t, coin, i in scans:
            cs = data[coin]
            close_ms = t + HOUR
            day = datetime.fromtimestamp(close_ms / 1000, timezone.utc).astimezone(sa.TZ).strftime("%Y-%m-%d")
            if (coin, day) in traded:
                continue
            past = [s for s in stops if s[0] <= close_ms]          # only stops that have already happened
            if v["cooldown_h"] and any(c == coin and close_ms - x < v["cooldown_h"] * HOUR for x, c, _ in past):
                continue
            if v["day_brake"] and sum(1 for _, _, d in past if d == day) >= v["day_brake"]:
                continue
            bi = btc_idx.get(t)
            if bi is None or bt.btc_blocks_at(btc, bi):
                continue
            open_until = [x for x in open_until if x > close_ms]
            if len(open_until) >= v["max_open"]:
                continue
            s = setup(cs[i - bt.WINDOW + 1:i + 1], (coin, i), v)
            if not s:
                continue
            o = follow(s, cs[i + 1:], v)
            if not o:
                continue
            traded.add((coin, day))
            exit_ms = close_ms + o["held"] * HOUR
            open_until.append(exit_ms)
            if o["stopped"]:
                xday = datetime.fromtimestamp(exit_ms / 1000, timezone.utc).astimezone(sa.TZ).strftime("%Y-%m-%d")
                stops.append((exit_ms, coin, xday))
            trades.append({**o, "coin": coin, "t": close_ms, "score": s["score"]})
        out[name] = trades
    global TRADES_OUT
    TRADES_OUT = out

    def line(name, tr):
        rs = [x["r"] for x in tr]
        if not rs:
            return f"{name:<42}   0"
        w = [r for r in rs if r > 0]
        cum = pk = dd = 0
        for r in rs:
            cum += r; pk = max(pk, cum); dd = min(dd, cum - pk)
        return (f"{name:<42}{len(rs):>4}{100*len(w)/len(rs):>5.0f}%{100*sum(x['stopped'] for x in tr)/len(tr):>6.0f}%"
                f"{sum(rs):>+8.1f}{sum(rs)/len(rs):>+7.2f}{dd:>+8.1f}")
    print(f"\n{days} days to {datetime.fromtimestamp(end_ms/1000, timezone.utc):%d %b %H:%M} UTC, {len(data)} coins")
    for lab, since in [("WHOLE PERIOD", first), ("LAST 30 DAYS", end_ms - 30 * 24 * HOUR - 24 * HOUR),
                       ("LAST 14 DAYS", end_ms - 14 * 24 * HOUR - 24 * HOUR)]:
        print(f"\n{lab}\n{'rules':<42}{'n':>4}{'win':>6}{'stop':>7}{'totR':>8}{'avgR':>7}{'worst':>8}")
        for name, tr in out.items():
            print(line(name, [x for x in tr if x["t"] >= since]))
    print("\nLive now, R by week (Mon-Sun, Dublin):")
    wk = {}
    for x in out["Live now (new targets, max 3)"]:
        d = datetime.fromtimestamp(x["t"] / 1000, timezone.utc).astimezone(sa.TZ)
        k = d.strftime("%G-W%V")
        wk.setdefault(k, []).append(x["r"])
    old = {}
    for x in out["Old targets (before 1 Dec), max 3"]:
        k = datetime.fromtimestamp(x["t"] / 1000, timezone.utc).astimezone(sa.TZ).strftime("%G-W%V")
        old.setdefault(k, []).append(x["r"])
    for k in sorted(wk):
        print(f"  {k}: {len(wk[k]):>3} trades {sum(wk[k]):+6.1f}R   (old targets {sum(old.get(k, [])):+6.1f}R)")


if __name__ == "__main__":
    main()
