#!/usr/bin/env python3
"""Take-profit study (1 Dec 2026): the live entry rules with different exits. Read-only: no orders, no state.
Usage: python backtest/tp_study.py [--refresh] [--days N]. Results are in reviews/trade-lessons.md (1 Dec)."""
import sys, os, time, json
from datetime import datetime, timezone
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "backtest"))
import backtest as bt
import short_alert as sa
from moon_dump_monitor import calc_atr, get_all_sr_levels, score_short_readiness

HOUR = bt.HOUR
FEE = bt.FEE_ROUND_TRIP
refresh = "--refresh" in sys.argv
days = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 125

VARIANTS = {
    # name: dict(levels=..., k1, k2, f, after, hold, skip_near)
    "A live: half TP1, half TP2":                 dict(levels="live"),
    "B live levels, all out at TP1":              dict(levels="live", f=1.0),
    "C live levels, all out at TP2":              dict(levels="live", f=0.0),
    "D TP1>=0.75R, TP2>=1.5R (true R)":           dict(levels="true", k1=0.75, k2=1.5),
    "E TP1>=1R, TP2>=2R (true R)":                dict(levels="true", k1=1.0, k2=2.0),
    "F TP1>=1R, TP2>=2.5R":                       dict(levels="true", k1=1.0, k2=2.5),
    "G live TP1, runner trails 1R, 24h":          dict(levels="live", after="trail", trail=1.0),
    "H live TP1, runner trails 1R, 48h":          dict(levels="live", after="trail", trail=1.0, hold=48),
    "I TP1>=1R, runner trails 1R, 48h":           dict(levels="true", k1=1.0, k2=2.0, after="trail", trail=1.0, hold=48),
    "J live TP1 1/3, TP2 1/3, runner 1/3 48h":    dict(levels="live", after="third", trail=1.0, hold=48),
    "K live, hold 48h":                           dict(levels="live", hold=48),
    "L skip if strong support within 0.5R":       dict(levels="live", skip_near=0.5),
    "M skip if strong support within 0.75R":      dict(levels="live", skip_near=0.75),
    "R TP1>=1.5R, TP2>=2.5R (true R)":           dict(levels="true", k1=1.5, k2=2.5),
    "N skip if TP2 < 1R (true)":                  dict(levels="live", min_tp2_r=1.0),
    "O TP1>=1R TP2>=2R + skip support<0.5R":      dict(levels="true", k1=1.0, k2=2.0, skip_near=0.5),
    "P live + no re-short 24h after a stop":      dict(levels="live", cooldown_h=24),
    "Q live + no re-short 48h after a stop":      dict(levels="live", cooldown_h=48),
}
DEF = dict(levels="live", k1=0.75, k2=1.5, f=sa.TP1_CLOSE_FRACTION, after="tp2", trail=1.0, hold=24,
           skip_near=0.0, min_tp2_r=0.0, cooldown_h=0)
MEMO = {}


def setup(win, key, v):
    if key not in MEMO:
        sd = score_short_readiness(win, 0.0)
        ok = not (sd["bounce_risk"] == "CRITICAL" or sd["score"] < sa.MIN_SCORE or
                  sd["hours_since_peak"] < sa.MIN_HOURS_SINCE_PEAK or sd["drop_from_peak"] > sa.MAX_DROP_FROM_PEAK)
        MEMO[key] = (sd, ok, get_all_sr_levels(win) if ok else None, sa.trade_levels(win, sd["peak_price"]) if ok else None)
    sd, ok, sr, live = MEMO[key]
    if not ok:
        return None
    entry, stop = live["entry"], live["stop"]
    R = stop - entry
    if R <= 0:
        return None
    strong = [s["price"] for s in sr.get("supports", []) if s["strength"] >= 2 and s["price"] < entry]
    if v["levels"] == "live":
        tp1, tp2 = live["tp1"], live["tp2"]
    else:
        atr = calc_atr(win) or 0
        cap = entry * (1 - sa.MAX_TP_PCT / 100)
        c1 = [p for p in strong if p <= entry - v["k1"] * R]
        tp1 = c1[0] if c1 else min(entry - v["k1"] * R, entry - 2 * atr)
        tp1 = max(tp1, cap)
        c2 = [p for p in strong if p <= min(tp1 * 0.995, entry - v["k2"] * R)]
        tp2 = c2[0] if c2 else min(entry - v["k2"] * R, tp1 * 0.995)
        tp2 = max(tp2, cap)
    if tp1 >= entry:
        return None
    if v["skip_near"] and strong and strong[0] > entry - v["skip_near"] * R:
        return None
    if v["min_tp2_r"] and (entry - tp2) < v["min_tp2_r"] * R:
        return None
    return dict(entry=entry, stop=stop, tp1=tp1, tp2=tp2, R=R, tp1_r=(entry - tp1) / R, tp2_r=(entry - tp2) / R)


def follow(t, after, v):
    entry, stop0, tp1, tp2, R = t["entry"], t["stop"], t["tp1"], t["tp2"], t["R"]
    be = entry * (1 - sa.BREAKEVEN_PCT / 100)
    ready = lambda px: px < be * (1 - sa.BREAKEVEN_MARGIN_PCT / 100)
    hold = v["hold"]
    if len(after) < hold:
        return None
    mode = v["after"]
    # portions: list of (fraction, target or None for runner)
    if mode == "third":
        parts = [[1 / 3, tp1, None], [1 / 3, tp2, None], [1 / 3, None, None]]
    elif mode == "trail":
        parts = [[v["f"], tp1, None], [1 - v["f"], None, None]]
    else:
        parts = [[v["f"], tp1, None], [1 - v["f"], tp2, None]]
    parts = [p for p in parts if p[0] > 0]
    stop, tp1_hit, low, held = stop0, False, entry, 0
    mae = 0.0
    for c in after[:hold]:
        held += 1
        h, lo, cl = float(c["h"]), float(c["l"]), float(c["c"])
        if h >= stop:
            for p in parts:
                if p[2] is None:
                    p[2] = stop
            break
        mae = max(mae, (h - entry) / R)
        for p in parts:
            if p[2] is None and p[1] is not None and lo <= p[1]:
                p[2] = p[1]
        if lo <= tp1:
            tp1_hit = True
        low = min(low, lo)
        if v.get("be_at") and low <= entry - v["be_at"] * R and ready(cl):
            stop = min(stop, be)
        if all(p[2] is not None for p in parts):
            break
        if tp1_hit:
            if stop >= stop0 and ready(cl):
                stop = be
            if mode in ("trail", "third") and stop < stop0:
                stop = min(stop, low + v["trail"] * R)
    else:
        cl = float(after[hold - 1]["c"])
        for p in parts:
            if p[2] is None:
                p[2] = cl
    gain = sum(p[0] * (entry - p[2]) for p in parts)
    r = (gain - FEE * entry) / R
    return dict(r=r, held=held, tp1_hit=tp1_hit, tp2_hit=lo_hit(parts, tp2), mae=mae, stopped_full=(not tp1_hit and r < -0.5))


def lo_hit(parts, tp2):
    return any(p[1] == tp2 and p[2] == tp2 for p in parts)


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
        open_until, traded, trades, stopped_at = [], set(), [], {}
        for t, coin, i in scans:
            cs = data[coin]
            day = datetime.fromtimestamp(t / 1000, timezone.utc).astimezone(sa.TZ).strftime("%Y-%m-%d")
            if (coin, day) in traded:
                continue
            close_ms = t + HOUR
            if v["cooldown_h"] and close_ms - stopped_at.get(coin, -10**15) < v["cooldown_h"] * HOUR:
                continue
            bi = btc_idx.get(t)
            if bi is None or bt.btc_blocks_at(btc, bi):
                continue
            open_until = [x for x in open_until if x > close_ms]
            if len(open_until) >= sa.MAX_OPEN_SHORTS:
                continue
            s = setup(cs[i - bt.WINDOW + 1:i + 1], (coin, i), v)
            if not s:
                continue
            o = follow(s, cs[i + 1:], v)
            if not o:
                continue
            traded.add((coin, day))
            open_until.append(close_ms + o["held"] * HOUR)
            if o["stopped_full"]:
                stopped_at[coin] = close_ms + o["held"] * HOUR
            trades.append({**s, **o, "coin": coin, "t": close_ms})
        out[name] = trades
    print(f"\n{days} days to {datetime.fromtimestamp(end_ms/1000, timezone.utc):%d %b %H:%M} UTC, {len(data)} coins\n")
    print(f"{'variant':<42}{'n':>4}{'win%':>6}{'avgW':>6}{'avgL':>7}{'TP1%':>6}{'TP2%':>6}{'totR':>7}{'PF':>6}{'worst':>7}{'1stH':>6}{'2ndH':>6}")
    for name, tr in out.items():
        rs = [x["r"] for x in tr]
        if not rs:
            continue
        w = [r for r in rs if r > 0]; l = [r for r in rs if r <= 0]
        cum = pk = dd = 0
        for r in rs:
            cum += r; pk = max(pk, cum); dd = min(dd, cum - pk)
        half = len(rs) // 2
        pf = sum(w) / -sum(l) if l and sum(l) else 99
        print(f"{name:<42}{len(rs):>4}{100*len(w)/len(rs):>5.0f}%{(sum(w)/len(w) if w else 0):>6.2f}{(sum(l)/len(l) if l else 0):>7.2f}"
              f"{100*sum(x['tp1_hit'] for x in tr)/len(tr):>5.0f}%{100*sum(x['tp2_hit'] for x in tr)/len(tr):>5.0f}%"
              f"{sum(rs):>+7.1f}{pf:>6.2f}{dd:>+7.1f}{sum(rs[:half]):>+6.1f}{sum(rs[half:]):>+6.1f}")
    base = out["A live: half TP1, half TP2"]
    import statistics as st
    print("\nbaseline median TP1 R", round(st.median(x["tp1_r"] for x in base), 2), " TP2 R", round(st.median(x["tp2_r"] for x in base), 2))
    win = [x for x in base if x["tp1_hit"]]
    print("winners' worst move against (R): median", round(st.median(x["mae"] for x in win), 2),
          " 80th pct", round(sorted(x["mae"] for x in win)[int(.8 * len(win))], 2))


if __name__ == "__main__":
    main()
