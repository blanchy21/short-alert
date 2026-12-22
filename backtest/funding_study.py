#!/usr/bin/env python3
"""Funding study (22 Dec 2026): does the live funding filter (skip when hourly funding < MIN_FUNDING) help? Read-only.

Usage: python backtest/funding_study.py
Runs the rules_study backtest with and without the filter, using Hyperliquid's real hourly funding history, and
reports R before and after the funding a short pays or receives while open (cost counted on the full position, so a
little pessimistic after TP1).
"""
import sys, time, json, os, bisect
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import backtest as bt, short_alert as sa, rules_study as rs
from datetime import datetime, timezone
H = bt.HOUR
OLD_FILTER = -0.0002   # the live funding filter until 22 Dec 2026 (hourly rate)
CACHE = os.path.join(HERE, "cache", "funding.json")
FUND = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
end_ms = (int(time.time()*1000)//H)*H; start_ms = end_ms - (132*24)*H
def funding(coin):
    if coin not in FUND:
        out, t = [], start_ms
        while t < end_ms:
            r = bt.post({"type":"fundingHistory","coin":coin,"startTime":t,"endTime":end_ms})
            if not r: break
            out += [(int(f["time"]), float(f["fundingRate"])) for f in r]
            nt = int(r[-1]["time"]) + 1
            if nt <= t or len(r) < 2: break
            t = nt; time.sleep(0.05)
        FUND[coin] = out
    return FUND[coin]
def rate_at(coin, ms):
    f = funding(coin); ts = [x[0] for x in f]; k = bisect.bisect_right(ts, ms) - 1
    return f[k][1] if k >= 0 else 0.0
def sum_rates(coin, a, b):
    return sum(r for t, r in funding(coin) if a < t <= b)

orig_setup, orig_follow = rs.setup, rs.follow
def setup(win, key, v):
    s = orig_setup(win, key, v)
    if s and v.get("ff"):
        close = int(win[-1]["t"]) + H
        if rate_at(key[0], close) < OLD_FILTER:
            return None
    return s
def follow(t, after, v):
    o = orig_follow(t, after, v)
    if o: o.update(entry=t["entry"], Rd=t["R"])
    return o
rs.setup, rs.follow = setup, follow
rs.VARIANTS = {
  "Max 1, no funding filter (backtest so far)": dict(max_open=1),
  "Max 1 + funding filter (LIVE)": dict(max_open=1, ff=True),
  "Max 3, no funding filter": dict(max_open=3),
  "Max 3 + funding filter": dict(max_open=3, ff=True),
}
try: rs.main()
except KeyError: pass
json.dump(FUND, open(CACHE, "w"))
def stats(tr, since=0):
    tr = [x for x in tr if x["t"] >= since]
    g = [x["r"] for x in tr]
    n = [x["r"] + sum_rates(x["coin"], x["t"], x["t"] + x["held"]*H) * x["entry"] / x["Rd"] for x in tr]
    def worst(rs_):
        c = p = d = 0
        for r in rs_: c += r; p = max(p, c); d = min(d, c - p)
        return d
    return len(tr), sum(g), sum(n), worst(n)
now = end_ms
print(f"\n{'rules':<44}{'n':>4}{'gross':>8}{'net fund':>10}{'worst':>8} | last 30d net | last 14d net")
for name, tr in rs.TRADES_OUT.items():
    a = stats(tr); b = stats(tr, now-31*24*H); c = stats(tr, now-15*24*H)
    print(f"{name:<44}{a[0]:>4}{a[1]:>+8.1f}{a[2]:>+10.1f}{a[3]:>+8.1f} | {b[0]:>3} {b[2]:>+6.1f}R | {c[0]:>3} {c[2]:>+6.1f}R")
blocked = []
for x in rs.TRADES_OUT["Max 3, no funding filter"]:
    if rate_at(x["coin"], x["t"]) < OLD_FILTER:
        blocked.append((x, x["r"] + sum_rates(x["coin"], x["t"], x["t"]+x["held"]*H)*x["entry"]/x["Rd"]))
print(f"\nMax-3 trades the funding filter would block: {len(blocked)}, gross {sum(b[0]['r'] for b in blocked):+.1f}R, net of funding {sum(b[1] for b in blocked):+.1f}R, stopped {sum(b[0]['stopped'] for b in blocked)}")
for x, net in blocked:
    print(f"  {datetime.fromtimestamp(x['t']/1000, timezone.utc):%d %b %H:%M} {x['coin']:<9} fund {rate_at(x['coin'],x['t'])*100:+.3f}%/h {x['why']:<10} gross {x['r']:+.2f} net {net:+.2f}")
