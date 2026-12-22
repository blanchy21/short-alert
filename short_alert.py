#!/usr/bin/env python3
"""
Short Alert - hourly moon-dump short alerts for Hyperliquid (paper mode).

Uses moon_dump_monitor.py's scoring unchanged, plus the Short Seller rules:
  - score 55+ and NOT in the Day 2 bounce zone (peak > 24h ago)
  - "rolled over": peak at least 1h ago AND price at least 1% below the peak
  - BTC filter: no new shorts while BTC is above a rising 4h EMA21
  - stop = 1.5x ATR above entry, but at least 2% above the peak; capped at 10%; TP1 no further than -20%
  - one alert per coin per day, max hold 24h
  - Grokbot sizing: risk up to 10% of the pot, margin <= 25% of the pot, <= 5x isolated,
    max 3 open shorts, total open risk + today's losses <= 20% of the day-start pot,
    daily stop at -20% of the day-start pot, BTC/ETH excluded

Sends Telegram alerts and keeps a trade log in state/state.json.

TRADING_MODE=paper (default): places NO orders, paper-trades only.
TRADING_MODE=live: places a real short on Hyperliquid with an exchange-side
stop-loss and TP1 (see hl_trader.py). Switching back to paper stops new live
trades; any live trades already open keep being managed until they close.
"""

import json
import os
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import requests

from moon_dump_monitor import (
    MIN_PUMP_PCT,
    MIN_VOLUME_USD,
    calc_24h_change,
    calc_atr,
    calc_ema,
    fetch_candles,
    fetch_meta_and_contexts,
    get_all_sr_levels,
    score_short_readiness,
)

# ---------------------------------------------------------------- settings
MIN_SCORE = 55
NEAR_MISS_SCORE = 45          # 45-54 gets logged as a near-miss
MIN_HOURS_SINCE_PEAK = 1
MIN_MINUTES_SINCE_PEAK = 60   # real age of the peak, on 5m candles (added 3 Dec 2026: "1h" on hourly candles
                              # could be 6 minutes, e.g. STRK 3 Dec; the backtest always entered 60+ min after)
MAX_DROP_FROM_PEAK = -2.0     # price must be at least 2% below the peak (3% on 9-14 Nov 2026, 1% on 14-16 Nov)
STOP_ATR_MULT = 1.5
MAX_STOP_PCT = 10.0
STOP_ABOVE_PEAK_PCT = 2.0     # stop at least 2% above the pump peak (added 9 Nov 2026)
MAX_HOLD_HOURS = 24
# Sizing and caps - matched to Grokbot's Short Seller
RISK_PCT_OF_POT = 10.0        # risk up to 10% of the pot per trade (loss if the stop hits)
MAX_MARGIN_PCT_OF_POT = 25.0  # each short uses at most a quarter of the pot as margin
MAX_LEVERAGE = 5              # isolated, stepped down so liquidation sits well beyond the stop
LIQ_BUFFER_MULT = 1.5         # liquidation at least 1.5x the stop distance away
MAX_OPEN_SHORTS = 1           # 3 until 9 Dec 2026; max 1 had the same backtest profit with a -2.8R worst run, not -10.5R
MAX_TOTAL_RISK_PCT = 20.0     # open shorts at their stops + today's losses <= 20% of day-start pot
DAILY_LOSS_PCT = 20.0         # daily stop: 20% of the day-start pot
MAX_TP_PCT = 20.0             # take profit no further than 20% below entry
TP1_CLOSE_FRACTION = 0.5      # take half at TP1, the rest at TP2
FEE_ROUND_TRIP = 0.0009        # 0.045% taker in and out (used only to estimate P&L when fills are missing)
BREAKEVEN_PCT = 0.1           # after TP1, stop moves to 0.1% below entry (covers both fees)
BREAKEVEN_MARGIN_PCT = 0.3    # ...but only once price is at least 0.3% below that level (else it fires at once)
OLD_MAX_DROP_FROM_PEAK = -1.0 # the rule before 9 Nov 2026; used only to label blocked setups in the log
MIN_TP1_R = 1.5               # TP1 at least 1.5x the real stop distance below entry (0.75x before widening until 1 Dec 2026)
MIN_TP2_R = 2.5               # TP2 at least 2.5x the real stop distance below entry (added 1 Dec 2026, TP study)
EXCLUDED_COINS = {"BTC", "ETH"}
MIN_FUNDING = None            # funding filter off from 22 Dec 2026 (was -0.0002/h: it blocked 18 trades in 130 days, 13 won,
                              # +7.9R after funding; backtest/funding_study.py). Set a negative hourly rate to turn it back on
OI_HISTORY_MS = 2 * 3_600_000 # keep 2h of open-interest snapshots per candidate coin (log only, for the review)
PAPER_START_POT = 58.0        # paper mode's starting pot (USD)
LEGACY_RISK_USD = 1.16        # risk of trades logged before sizing changed
BTC_EMA_PERIOD = 21           # on 4h candles
TALLY_HOUR_LOCAL = 21         # 21:00 Dublin
TZ = ZoneInfo("Europe/Dublin")

TRADING_MODE = os.environ.get("TRADING_MODE", "paper").strip().lower()
LIVE = TRADING_MODE == "live"

STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state", "state.json")
HOUR_MS = 3_600_000
ENTRY_WINDOW_MIN = 10         # new shorts only in the first 10 minutes after an hourly close (added 9 Dec 2026)


# ---------------------------------------------------------------- helpers
def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def fmt(p: float) -> str:
    return f"{p:.6g}"


def send_telegram(text: str) -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    print("\n" + text + "\n")
    if not token or not chat_id:
        print("(Telegram not configured - message printed only)")
        return
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
            timeout=15,
        )
        if not r.ok:
            print(f"Telegram error {r.status_code}: {r.text[:200]}")
    except requests.RequestException as e:
        print(f"Telegram send failed: {e}")


def warn_once(state: dict, key: str, text: str) -> None:
    """Send a warning to Telegram at most once per Dublin day per key (scans run every 5 min)."""
    sent = state.setdefault("warned_today", {})
    if sent.get(key) == state.get("date"):
        print(text)
        return
    sent[key] = state.get("date")
    send_telegram(text)


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return json.load(f)
    return {"date": "", "alerted_today": [], "near_misses_today": {},
            "paper_pnl_today": 0.0, "last_tally_date": "", "open": [], "closed": []}


def save_state(state: dict) -> None:
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    state["closed"] = state["closed"][-500:]
    state["blocked_closed"] = state.get("blocked_closed", [])[-500:]
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def roll_day(state: dict, today: str) -> None:
    if state.get("date") != today:
        state["date"] = today
        state["alerted_today"] = []
        state["near_misses_today"] = {}
        state["blocked_today"] = []
        state["paper_pnl_today"] = 0.0
        state["day_start_pot"] = None


def note_near_miss(state: dict, coin: str, score: int, why: str) -> None:
    """Keep each coin's highest score of the day (and the reason it didn't trade at that score)."""
    old = state["near_misses_today"].get(coin)
    try:
        old_score = int(str(old).split(",")[0]) if old else -1
    except ValueError:
        old_score = -1
    if score > old_score:
        state["near_misses_today"][coin] = f"{score}, {why}"


# ---------------------------------------------------------------- sizing
def pick_leverage(stop_pct: float, coin_max_lev: int) -> int:
    """Highest leverage <= MAX_LEVERAGE whose liquidation is LIQ_BUFFER_MULT x beyond the stop."""
    coin_max_lev = max(1, int(coin_max_lev or MAX_LEVERAGE))
    mm = 1 / (2 * coin_max_lev)  # Hyperliquid maintenance margin ~ half the initial margin at max leverage
    for lev in range(min(MAX_LEVERAGE, coin_max_lev), 0, -1):
        if (1 / lev - mm) * 100 >= LIQ_BUFFER_MULT * stop_pct:
            return lev
    return 1


def size_trade(pot: float, day_start_pot: float, open_risk: float, loss_today: float,
               stop_pct: float, lev: int) -> dict:
    """Returns {notional, risk_usd, lev} or {'block': reason}."""
    room = MAX_TOTAL_RISK_PCT / 100 * day_start_pot - open_risk - loss_today
    risk = min(RISK_PCT_OF_POT / 100 * pot, room)
    if risk <= 0:
        return {"block": f"risk cap full (open ${open_risk:.2f} + losses ${loss_today:.2f})"}
    notional = min(risk / (stop_pct / 100), MAX_MARGIN_PCT_OF_POT / 100 * pot * lev)
    if notional < 10:
        return {"block": f"size ${notional:.2f} under $10 minimum"}
    return {"notional": round(notional, 2), "risk_usd": round(notional * stop_pct / 100, 2), "lev": lev}


def trade_risk(t: dict) -> float:
    return t.get("risk_usd", LEGACY_RISK_USD)


# ---------------------------------------------------------------- market data
def fetch_market(tries: int = 4):
    """Hyperliquid sometimes returns an empty reply for a moment; retry before giving up."""
    for i in range(tries):
        try:
            return fetch_meta_and_contexts()
        except Exception as e:
            if i == tries - 1:
                raise
            print(f"Market data fetch failed ({type(e).__name__}), retrying in {5 * (i + 1)}s")
            time.sleep(5 * (i + 1))


# ---------------------------------------------------------------- BTC filter
def btc_filter() -> dict:
    candles = fetch_candles("BTC", "4h", 80)
    closes = [float(c["c"]) for c in candles] if isinstance(candles, list) else []
    if len(closes) < BTC_EMA_PERIOD + 2:
        # No data: fail safe and block new shorts
        return {"blocks": True, "note": "BTC data unavailable - blocking new shorts"}
    ema = calc_ema(closes, BTC_EMA_PERIOD)
    above, rising = closes[-1] > ema[-1], ema[-1] > ema[-2]
    blocks = above and rising
    trend = "uptrend (above rising 4h EMA)" if blocks else (
        "below 4h EMA" if not above else "above a flat/falling 4h EMA")
    return {"blocks": blocks, "price": closes[-1], "ema": ema[-1], "note": f"BTC {trend}"}


# ---------------------------------------------------------------- peak age
def minutes_since_peak(coin: str, peak_price: float, hours_since_peak: int) -> float | None:
    """Real minutes since the pump peak, from 5m candles. Only needed when the hourly count says under 2h:
    a peak 2+ hourly candles back is always at least 60 minutes old. Returns 0 if the data is missing (fail safe)."""
    if hours_since_peak >= 2 or not peak_price:
        return None
    cs = fetch_candles(coin, "5m", 36)
    if not isinstance(cs, list) or not cs:
        return 0.0
    at_peak = [c for c in cs if float(c["h"]) >= peak_price * 0.9995]
    if not at_peak:
        return 0.0
    peak_end_ms = int(at_peak[-1]["t"]) + 300_000
    return max(0.0, (time.time() * 1000 - peak_end_ms) / 60_000)


# ---------------------------------------------------------------- trade levels
def trade_levels(candles: list, peak_price: float | None = None) -> dict:
    entry = float(candles[-1]["c"])
    atr = calc_atr(candles)
    stop = entry + STOP_ATR_MULT * atr if atr else entry * 1.02
    stop = min(stop, entry * (1 + MAX_STOP_PCT / 100))
    # Stop clear of the pump peak: retests of a fresh high often wick just past it (W, MET, BIO).
    if peak_price and STOP_ABOVE_PEAK_PCT:
        stop = min(max(stop, peak_price * (1 + STOP_ABOVE_PEAK_PCT / 100)), entry * (1 + MAX_STOP_PCT / 100))

    sr = get_all_sr_levels(candles)
    # Targets are measured against the real (final) stop. Before 1 Dec 2026 TP1 was at least 0.75x the
    # ATR stop, so after widening it sat near 0.6R: winners averaged +0.7R against -1.1R losses.
    # Pumped coins fall through nearby supports, so the targets skip them (backtest/tp_study.py).
    risk = stop - entry
    min_tp1 = entry - MIN_TP1_R * risk
    min_tp2 = entry - MIN_TP2_R * risk
    strong = [s for s in sr.get("supports", []) if s["strength"] >= 2]
    c1 = [s for s in strong if s["price"] <= min_tp1]
    if c1:
        tp1, tp1_src = c1[0]["price"], c1[0]["type"]
    else:
        tp1, tp1_src = min_tp1, f"{MIN_TP1_R:g}R"
    if tp1 < entry * (1 - MAX_TP_PCT / 100):
        tp1, tp1_src = entry * (1 - MAX_TP_PCT / 100), f"-{MAX_TP_PCT:.0f}% cap"
    # TP2: first strong support at least MIN_TP2_R below entry (and 0.5% below TP1), else exactly MIN_TP2_R
    c2 = [s for s in strong if s["price"] <= min(min_tp2, tp1 * 0.995)]
    if c2:
        tp2, tp2_src = c2[0]["price"], c2[0]["type"]
    else:
        tp2, tp2_src = min(min_tp2, tp1 * 0.995), f"{MIN_TP2_R:g}R"
    if tp2 < entry * (1 - MAX_TP_PCT / 100):
        tp2, tp2_src = entry * (1 - MAX_TP_PCT / 100), f"-{MAX_TP_PCT:.0f}% cap"
    resist = sr.get("resistances", [])
    return {
        "entry": entry, "stop": stop, "tp1": tp1, "tp1_src": tp1_src,
        "tp2": tp2, "tp2_src": tp2_src, "tp2_pct": (tp2 - entry) / entry * 100,
        "res_stop": resist[0]["price"] if resist else None,
        "risk_pct": (stop - entry) / entry * 100,
        "tp1_pct": (tp1 - entry) / entry * 100,
    }


# ---------------------------------------------------------------- live trader
def get_trader():
    """Return a hl_trader.Trader, or (None, error text)."""
    try:
        from hl_trader import Trader
        return Trader(), None
    except Exception as e:  # missing keys, SDK, network...
        return None, str(e)


def breakeven_px(t: dict) -> float:
    return t["entry"] * (1 - BREAKEVEN_PCT / 100)


def stop_moved(t: dict) -> bool:
    """True once the stop has been moved to break-even."""
    return t["stop"] < t.get("stop0", t["stop"])


def breakeven_ready(t: dict, price) -> bool:
    """Break-even stop can go in: price is clearly below it, so the buy-stop won't fire straight away."""
    return price is not None and price < breakeven_px(t) * (1 - BREAKEVEN_MARGIN_PCT / 100)


def classify_exit(t: dict, last_px: float) -> str:
    """Name the exit from where the final fill happened."""
    if t.get("tp2") and last_px <= t["tp2"] * 1.005:
        return "TP1 + TP2"
    if t.get("tp1_hit"):
        if last_px >= t["stop"] * 0.995:
            return "TP1 + break-even stop" if stop_moved(t) else "TP1 + STOP"
        return "TP1 + CLOSED"
    if last_px >= t["stop"] * 0.995:
        return "STOP"
    if last_px <= t["tp1"] * 1.005:
        return "TP1"
    return "CLOSED"


def manage_live_trade(t: dict, trader, marks: dict, now_ms: int):
    """Returns ("open", message|None) or ("closed", (exit_px, reason, pnl_usd))."""
    coin = t["coin"]
    pos = abs(trader.position(coin))
    if pos > 0:
        # TP1 filled (position shrank): move the stop to break-even for the rest, once price is below it.
        # If price has bounced above break-even, a stop there would fire at once: keep the original stop for now.
        msg = None
        if t.get("tp2") and not t.get("tp1_hit") and pos < t["size"] * 0.75:
            t["tp1_hit"] = True
            msg = f"🎯 LIVE TP1 hit {coin} — {fmt(t['size'] - pos)} closed at ~{fmt(t['tp1'])}\n"
            if not breakeven_ready(t, marks.get(coin)):
                msg += (f"Price {fmt(marks.get(coin, 0))} is above break-even {fmt(breakeven_px(t))}: "
                        f"keeping stop {fmt(t['stop'])} until it drops back | TP2 {fmt(t['tp2'])}")
        if t.get("tp1_hit") and t.get("tp2") and not stop_moved(t) and breakeven_ready(t, marks.get(coin)):
            new_stop = trader.move_stop(coin, breakeven_px(t), t["tp2"])
            t["stop"] = new_stop
            msg = (msg or f"🎯 LIVE {coin}: price back below break-even\n") + (
                f"Stop moved to break-even {fmt(new_stop)} for the other {fmt(pos)} | TP2 {fmt(t['tp2'])}")
        if msg:
            return "open", msg
        if now_ms - t["entry_ms"] < MAX_HOLD_HOURS * HOUR_MS:
            return "open", None
        trader.close(coin)
        trader.wait_flat(coin)
        forced = "24h TIME EXIT" + (" (after TP1)" if t.get("tp1_hit") else "")
    else:
        trader.cancel_all(coin)  # leftover stop/TP order
        forced = None
    fills = trader.closing_fills(coin, t["entry_ms"])
    for _ in range(5):  # a fill we just made can take a few seconds to show (SUSHI 11 Dec was saved as $0.00)
        if fills is not None:
            break
        time.sleep(2)
        fills = trader.closing_fills(coin, t["entry_ms"])
    if fills is None:  # estimate from the mark rather than record $0.00
        px = marks.get(coin, t["entry"])
        est = (t["entry"] - px) * t.get("size", 0) - FEE_ROUND_TRIP * t["entry"] * t.get("size", 0)
        return "closed", (px, (forced or "CLOSED") + " (no fills found, P&L estimated)", est)
    return "closed", (fills["exit"], forced or classify_exit(t, fills.get("last_px", fills["exit"])), fills["pnl_usd"])


def paper_path(t: dict, candles: list, mark, now_ms: int) -> dict:
    """Replay a paper trade from its entry. Stop is checked before targets in each candle (conservative)."""
    stop0 = t.get("stop0", t["stop"])
    f = TP1_CLOSE_FRACTION if t.get("tp2") else 1.0
    tp1_hit, stop = False, stop0
    bars = [(float(c["h"]), float(c["l"]), float(c["c"])) for c in (candles if isinstance(candles, list) else [])
            if int(c["t"]) > t["entry_ms"]]  # candles that opened before entry are pre-trade
    if mark is not None:
        bars.append((mark, mark, mark))
    for h, l, c in bars:
        if not tp1_hit:
            if h >= stop:
                return {"tp1_hit": False, "stop": stop, "exit": stop, "reason": "STOP"}
            if l <= t["tp1"]:
                if f >= 1.0:
                    return {"tp1_hit": True, "stop": stop, "exit": t["tp1"], "reason": "TP1"}
                tp1_hit = True
                if breakeven_ready(t, c):
                    stop = breakeven_px(t)
                continue  # rest is judged from the next bar
        else:
            if h >= stop:
                moved = stop < stop0
                return {"tp1_hit": True, "stop": stop, "exit": stop,
                        "reason": "TP1 + break-even stop" if moved else "TP1 + STOP"}
            if l <= t["tp2"]:
                return {"tp1_hit": True, "stop": stop, "exit": t["tp2"], "reason": "TP1 + TP2"}
            if stop >= stop0 and breakeven_ready(t, c):
                stop = breakeven_px(t)
    if now_ms - t["entry_ms"] >= MAX_HOLD_HOURS * HOUR_MS and mark is not None:
        return {"tp1_hit": tp1_hit, "stop": stop, "exit": mark,
                "reason": "24h TIME EXIT" + (" (after TP1)" if tp1_hit else "")}
    return {"tp1_hit": tp1_hit, "stop": stop, "exit": None, "reason": None}


def paper_r(t: dict, exit_px: float, tp1_hit: bool) -> float:
    stop0 = t.get("stop0", t["stop"])
    risk = stop0 - t["entry"]
    if t.get("tp2") and tp1_hit:
        f = TP1_CLOSE_FRACTION
        return (f * (t["entry"] - t["tp1"]) + (1 - f) * (t["entry"] - exit_px)) / risk
    return (t["entry"] - exit_px) / risk


# ---------------------------------------------------------------- open trades
def close_trade(state: dict, t: dict, exit_px: float, reason: str, pnl: float, r_mult: float, kind: str) -> str:
    t.update({"exit": exit_px, "exit_reason": reason, "r": round(r_mult, 2),
              "pnl_usd": round(pnl, 2), "exit_time": now_utc().isoformat()})
    state["closed"].append(t)
    state["paper_pnl_today"] = round(state["paper_pnl_today"] + pnl, 2)
    icon = "✅" if pnl > 0 else "❌"
    after = " after fees" if kind == "LIVE" else ""
    return (f"{icon} {kind} CLOSE {t['coin']} — {reason}\n"
            f"Entry {fmt(t['entry'])} → exit {fmt(exit_px)} | {r_mult:+.2f}R ({pnl:+.2f} USD{after})")


def update_open_trades(state: dict, marks: dict, trader) -> list:
    """Manage open trades: TP1 (half) + break-even stop, TP2, stop, 24h. Returns Telegram messages."""
    msgs, still_open = [], []
    now_ms = int(time.time() * 1000)
    for t in state["open"]:
        t.setdefault("stop0", t["stop"])
        if t.get("live"):
            if trader is None:
                still_open.append(t)
                msgs.append(f"⚠️ Can't check LIVE {t['coin']} trade - Hyperliquid connection failed")
                continue
            try:
                status, info = manage_live_trade(t, trader, marks, now_ms)
            except Exception as e:
                still_open.append(t)
                msgs.append(f"⚠️ Error managing LIVE {t['coin']} trade: {e}")
                continue
            if status == "open":
                still_open.append(t)
                if info:
                    msgs.append(info)
                continue
            exit_px, reason, pnl = info
            msgs.append(close_trade(state, t, exit_px, reason, pnl, pnl / trade_risk(t), "LIVE"))
            continue

        candles = fetch_candles(t["coin"], "1h", MAX_HOLD_HOURS + 2)
        time.sleep(0.08)
        res = paper_path(t, candles, marks.get(t["coin"]), now_ms)
        if res["tp1_hit"] and t.get("tp2"):
            first, moved_now = not t.get("tp1_hit"), res["stop"] < t["stop"]
            t.update(tp1_hit=True, stop=res["stop"])
            if res["exit"] is None and (first or moved_now):
                head = f"🎯 PAPER TP1 hit {t['coin']} — half closed at {fmt(t['tp1'])}\n" if first else \
                       f"🎯 PAPER {t['coin']}: price back below break-even\n"
                tail = (f"Stop moved to break-even {fmt(res['stop'])}" if moved_now else
                        f"Price above break-even: keeping stop {fmt(res['stop'])} until it drops back")
                msgs.append(f"{head}{tail} | TP2 {fmt(t['tp2'])}")
        if res["exit"] is None:
            still_open.append(t)
            continue
        r_mult = paper_r(t, res["exit"], res["tp1_hit"])
        msgs.append(close_trade(state, t, res["exit"], res["reason"], r_mult * trade_risk(t), r_mult, "PAPER"))
    state["open"] = still_open
    return msgs


# ---------------------------------------------------------------- blocked setups (log only)
def note_oi(state: dict, candidates: list, now_ms: int) -> None:
    """Keep a short open-interest history for this scan's candidates and add each one's 1h change.
    Log only: recorded on trades and blocked setups so the review can see if rising OI goes with squeezes."""
    hist = state.setdefault("oi_hist", {})
    names = {c["coin"] for c in candidates}
    for coin in list(hist):
        if coin not in names:
            del hist[coin]
    for c in candidates:
        h = [x for x in hist.get(c["coin"], []) if now_ms - x[0] <= OI_HISTORY_MS]
        old = [x for x in h if now_ms - x[0] >= 55 * 60_000]   # snapshot about 1h ago, if we have one
        c["oi_chg_1h_pct"] = (round((c["oi"] / old[-1][1] - 1) * 100, 2)
                              if old and old[-1][1] > 0 and c["oi"] > 0 else None)
        h.append([now_ms, c["oi"]])
        hist[c["coin"]] = h


def oi_fields(cand: dict) -> dict:
    return {"funding": cand["funding"], "oi_usd": round(cand["oi_usd"]), "oi_chg_1h_pct": cand.get("oi_chg_1h_pct")}


def log_blocked(state: dict, coin: str, score: int, chg: float, sd: dict, candles: list, extra: dict = None) -> None:
    """A setup that scored enough but wasn't rolled over: record what the trade would have been.
    Log only - no order, no alert, no effect on the pot or limits. For the review of the rolled-over rule."""
    state.setdefault("blocked_today", [])
    if coin in state["blocked_today"]:
        return
    lv = trade_levels(candles)                         # levels under the rules before 9 Nov
    if lv["tp1"] >= lv["entry"]:
        return
    new_stop = trade_levels(candles, sd.get("peak_price"))["stop"]
    state["blocked_today"].append(coin)
    state.setdefault("blocked_open", []).append({
        "coin": coin, "score": score, "entry": lv["entry"], "stop": lv["stop"], "stop0": lv["stop"],
        "tp1": lv["tp1"], "tp2": lv.get("tp2"), "stop_new_rule": new_stop,
        "entry_ms": int(time.time() * 1000), "entry_time": now_utc().isoformat(), "change_24h": round(chg, 2),
        "hours_since_peak": sd["hours_since_peak"], "drop_from_peak": round(sd["drop_from_peak"], 2),
        # True = the rule before 9 Nov would have traded it (peak 1h+ ago, 1%+ below it)
        "old_rule_ok": bool(sd["hours_since_peak"] >= MIN_HOURS_SINCE_PEAK
                            and sd["drop_from_peak"] <= OLD_MAX_DROP_FROM_PEAK),
        **(extra or {}),
    })


def update_blocked(state: dict, marks: dict) -> None:
    """Follow blocked setups like paper trades, with the old stop and with the new rule's stop."""
    now_ms = int(time.time() * 1000)
    still = []
    for t in state.get("blocked_open", []):
        candles = fetch_candles(t["coin"], "1h", MAX_HOLD_HOURS + 2)
        time.sleep(0.08)
        mark = marks.get(t["coin"])
        if "r" not in t:                               # 1. with the stop the old rules would have used
            res = paper_path(t, candles, mark, now_ms)
            if res["exit"] is not None:
                t.update({"exit": res["exit"], "exit_reason": res["reason"],
                          "r": round(paper_r(t, res["exit"], res["tp1_hit"]), 2),
                          "exit_time": now_utc().isoformat()})
                print(f"blocked setup {t['coin']} (old stop): {t['exit_reason']} {t['r']:+.2f}R")
        if "r_new_stop" not in t:                      # 2. the same entry with the new rule's wider stop
            wide = {**t, "stop": t["stop_new_rule"], "stop0": t["stop_new_rule"]}
            res_w = paper_path(wide, candles, mark, now_ms)
            if res_w["exit"] is not None:
                t.update({"exit_reason_new_stop": res_w["reason"],
                          "r_new_stop": round(paper_r(wide, res_w["exit"], res_w["tp1_hit"]), 2)})
        if "r" in t and "r_new_stop" in t:
            state.setdefault("blocked_closed", []).append(t)
        else:
            still.append(t)
    state["blocked_open"] = still


# ---------------------------------------------------------------- daily tally
def tally_message(state: dict) -> str:
    today = state["date"]
    closed_today = [t for t in state["closed"]
                    if datetime.fromisoformat(t["exit_time"]).astimezone(TZ).strftime("%Y-%m-%d") == today]
    wins = sum(1 for t in closed_today if t["pnl_usd"] > 0)
    live_n = sum(1 for t in closed_today if t.get("live"))
    lines = [f"📊 SHORT ALERT — daily tally {today} | mode: {TRADING_MODE.upper()}",
             f"Alerts today: {len(state['alerted_today'])} {', '.join(state['alerted_today'])}".rstrip(),
             f"Trades closed: {len(closed_today)} ({live_n} live, {wins} won) | P&L {state['paper_pnl_today']:+.2f} USD",
             f"Pot at day start: ${state.get('day_start_pot') or 0:.2f}",
             f"Still open: {len(state['open'])} {', '.join(t['coin'] for t in state['open'])}".rstrip()]
    if state["near_misses_today"]:
        nm = "; ".join(f"{c} ({why})" for c, why in list(state["near_misses_today"].items())[:8])
        lines.append(f"Near-misses: {nm}")
    bc = state.get("blocked_closed", [])
    if bc or state.get("blocked_open"):
        would = [t for t in bc if t.get("old_rule_ok")]
        lines.append(f"Blocked by the rolled-over rule (log only): {len(state.get('blocked_open', []))} being followed, "
                     f"{len(bc)} finished; the {len(would)} the old rule would have traded: "
                     f"{sum(t['r'] for t in would):+.2f}R")
    allc = state["closed"]
    if allc:
        w = sum(1 for t in allc if t["pnl_usd"] > 0)
        tot = sum(t["pnl_usd"] for t in allc)
        avg_r = sum(t["r"] for t in allc) / len(allc)
        lines.append(f"Since start: {len(allc)} trades, {w}/{len(allc)} won, {tot:+.2f} USD, avg {avg_r:+.2f}R")
    return "\n".join(lines)


# ---------------------------------------------------------------- main
def main() -> None:
    state = load_state()
    local_now = now_utc().astimezone(TZ)
    today = local_now.strftime("%Y-%m-%d")
    roll_day(state, today)

    universe, ctxs = fetch_market()
    marks, candidates, max_lev = {}, [], {}
    for meta, ctx in zip(universe, ctxs):
        if meta.get("isDelisted"):
            continue
        try:
            coin = meta["name"]
            mark = float(ctx.get("markPx") or 0)
            prev = float(ctx.get("prevDayPx") or 0)
            vol = float(ctx.get("dayNtlVlm") or 0)
            funding = float(ctx.get("funding") or 0)
            oi = float(ctx.get("openInterest") or 0)
        except (TypeError, ValueError):
            continue
        if mark <= 0:
            continue
        marks[coin] = mark
        max_lev[coin] = meta.get("maxLeverage", MAX_LEVERAGE)
        if coin in EXCLUDED_COINS:
            continue
        # Cheap pre-filter on the exchange's 24h change; exact check on candles below
        if vol >= MIN_VOLUME_USD and prev > 0 and (mark - prev) / prev * 100 >= MIN_PUMP_PCT - 2:
            candidates.append({"coin": coin, "funding": funding, "oi": oi, "oi_usd": oi * mark})
    try:
        note_oi(state, candidates, int(time.time() * 1000))
    except Exception as e:
        print(f"Couldn't record open interest: {e}")

    # 0. Hyperliquid connection (live mode, or live trades still open)
    trader, trader_err = None, None
    if LIVE or any(t.get("live") for t in state["open"]):
        trader, trader_err = get_trader()
        if trader_err:
            print(f"Hyperliquid connection failed: {trader_err}")
            if LIVE:
                warn_once(state, "connection", f"⚠️ LIVE mode but Hyperliquid connection failed: {trader_err}\n"
                                               f"New setups will be paper-traded until fixed. "
                                               f"(This warning is sent once a day.)")
    print(f"Mode: {TRADING_MODE}" + (f" ({trader.network})" if trader else ""))

    # 1. Manage open trades
    for m in update_open_trades(state, marks, trader):
        if m.startswith("⚠️"):
            warn_once(state, m.split("\n")[0][:60], m)  # repeat problems: once a day
        else:
            send_telegram(m)
    try:
        update_blocked(state, marks)   # log only: setups the rolled-over rule blocked
    except Exception as e:
        print(f"Couldn't update blocked setups: {e}")

    # 2. Pot, caps and market filter
    pot, manual = None, set()
    if LIVE and trader:
        try:
            positions = trader.all_positions()
            # Positions the bot didn't open (Paul's manual trades) are ring-fenced: left alone, kept out of the
            # pot and the open-shorts count, and their coins aren't shorted by the bot.
            bot_coins = {t["coin"] for t in state["open"] if t.get("live")}
            manual = {p["coin"] for p in positions if p["coin"] not in bot_coins}
            pot = trader.pot(manual, positions)
        except Exception as e:
            warn_once(state, "pot", f"⚠️ Couldn't read Hyperliquid account value: {e}\nNew setups will be paper-traded.")
            trader = None
    if pot is None:
        pot = PAPER_START_POT + sum(t["pnl_usd"] for t in state["closed"] if not t.get("live"))
    if not state.get("day_start_pot"):
        state["day_start_pot"] = round(pot, 2)
    day_start_pot = state["day_start_pot"]
    loss_today = max(0.0, -state["paper_pnl_today"])
    day_stopped = loss_today >= DAILY_LOSS_PCT / 100 * day_start_pot
    open_coins = {t["coin"] for t in state["open"]} | manual   # coins the bot won't short
    bot_open = len(state["open"])                                # only the bot's trades use a slot
    print(f"Pot ${pot:.2f} (day start ${day_start_pot:.2f}) | open shorts {bot_open} | "
          f"today {state['paper_pnl_today']:+.2f}")
    if manual:
        print(f"Ring-fenced manual positions (not touched, not in pot): {', '.join(sorted(manual))}")

    btc = btc_filter()
    print(btc["note"])

    # 3. Score mooners, on finished hourly candles only (from 9 Dec 2026). Scoring the half-finished candle every
    # 5 minutes let mid-hour dips trigger shorts that the finished hour never confirmed: 9 such trades on 1-9 Dec,
    # 8 stopped. The backtest only sees finished candles, so live now trades what the backtest tests.
    now_ms = int(time.time() * 1000)
    in_window = (now_ms % HOUR_MS) < ENTRY_WINDOW_MIN * 60_000
    if not in_window:
        print(f"New shorts only in the first {ENTRY_WINDOW_MIN} min after the hour: scores shown, no entries")
    for cand in candidates:
        coin = cand["coin"]
        candles = fetch_candles(coin, "1h", 168)
        time.sleep(0.08)
        if isinstance(candles, list):
            candles = [c for c in candles if int(c["t"]) + HOUR_MS <= now_ms]   # drop the unfinished candle
        if not isinstance(candles, list) or len(candles) < 50:
            continue
        chg = calc_24h_change(candles)
        if chg is None or chg < MIN_PUMP_PCT:
            continue
        sd = score_short_readiness(candles, cand["funding"])
        rolled = sd["hours_since_peak"] >= MIN_HOURS_SINCE_PEAK and sd["drop_from_peak"] <= MAX_DROP_FROM_PEAK
        score = sd["score"]

        block = None
        if sd["bounce_risk"] == "CRITICAL":
            block = "Day 2 zone"
        elif score < MIN_SCORE:
            block = f"score {score}"
        elif not rolled:
            block = f"not rolled over ({sd['hours_since_peak']}h, {sd['drop_from_peak']:+.1f}%)"
        elif (peak_min := minutes_since_peak(coin, sd.get("peak_price"), sd["hours_since_peak"])) is not None \
                and peak_min < MIN_MINUTES_SINCE_PEAK:
            block = f"not rolled over (peak {peak_min:.0f} min ago, {sd['drop_from_peak']:+.1f}%)"
        elif btc["blocks"]:
            block = "BTC uptrend"
        elif coin in state["alerted_today"] or coin in open_coins:
            block = "already alerted/open today"
        elif MIN_FUNDING is not None and cand["funding"] < MIN_FUNDING:
            block = f"funding {cand['funding']*100:.4f}%/h too negative"
        elif day_stopped:
            block = "day-stop hit"
        elif bot_open >= MAX_OPEN_SHORTS:
            block = f"{MAX_OPEN_SHORTS} short{'s' if MAX_OPEN_SHORTS > 1 else ''} already open"
        elif not in_window:
            block = "waiting for the hourly close"

        print(f"{coin:<8} {chg:+6.1f}% score {score:>3} {sd['bounce_risk']:<8} -> {block or 'ALERT'}")

        if block:
            if score >= NEAR_MISS_SCORE and block not in ("already alerted/open today", "waiting for the hourly close"):
                note_near_miss(state, coin, score, block)
            # Scored enough and only the rolled-over rule stopped it: log what the trade would have been
            if (in_window and block.startswith("not rolled over") and not btc["blocks"]
                    and (MIN_FUNDING is None or cand["funding"] >= MIN_FUNDING)
                    and coin not in state["alerted_today"] and coin not in open_coins):
                try:
                    log_blocked(state, coin, score, chg, sd, candles, oi_fields(cand))
                except Exception as e:
                    print(f"         -> couldn't log blocked setup: {e}")
            continue

        lv = trade_levels(candles, sd.get("peak_price"))
        if lv["tp1"] >= lv["entry"]:
            continue

        open_risk = sum(trade_risk(t) for t in state["open"])
        sz = size_trade(pot, day_start_pot, open_risk, loss_today, lv["risk_pct"],
                        pick_leverage(lv["risk_pct"], max_lev.get(coin)))
        if "block" in sz:
            print(f"         -> skipped: {sz['block']}")
            note_near_miss(state, coin, score, sz["block"])
            continue

        live, order_error = None, None
        if LIVE and trader:
            try:
                live = trader.open_short(coin, sz["notional"], sz["lev"], lv["risk_pct"], -lv["tp1_pct"],
                                         -lv["tp2_pct"], TP1_CLOSE_FRACTION)
                lv.update(entry=live["entry"], stop=live["stop"], tp1=live["tp1"], tp2=live["tp2"])
                lv["risk_pct"] = (lv["stop"] - lv["entry"]) / lv["entry"] * 100
                lv["tp1_pct"] = (lv["tp1"] - lv["entry"]) / lv["entry"] * 100
                if lv["tp2"]:
                    lv["tp2_pct"] = (lv["tp2"] - lv["entry"]) / lv["entry"] * 100
                sz.update(notional=live["notional"], risk_usd=live["risk_usd"])
            except Exception as e:
                order_error = str(e)[:200]
                send_telegram(f"⚠️ LIVE order for {coin} not placed: {e}\nLogged as a paper trade instead.")
        size_line = (f"Size ${sz['notional']:.2f} at {sz['lev']}x isolated "
                     f"(margin ${sz['notional'] / sz['lev']:.2f}) | risk ${sz['risk_usd']:.2f} "
                     f"= {sz['risk_usd'] / pot * 100:.1f}% of ${pot:.2f} pot")
        if live:
            footer = (f"💰 LIVE SHORT OPEN on Hyperliquid{' TESTNET' if live['network'] == 'testnet' else ''}: "
                      f"{live['size']} {coin} — stop" + (" & TP orders placed" if not live.get("tp_error") else
                      f" placed, ⚠️ TP order REJECTED ({live['tp_error']}) — set it by hand or let stop/24h exit"))
        else:
            footer = "(Paper trade logged — no order placed)"

        if lv.get("tp2"):
            tp_lines = (f"TP1 {fmt(lv['tp1'])} ({lv['tp1_pct']:.1f}%, {lv['tp1_src']}) — close half, "
                        f"then stop to break-even\n"
                        f"TP2 {fmt(lv['tp2'])} ({lv['tp2_pct']:.1f}%, {lv['tp2_src']}) — the other half")
        else:
            tp_lines = f"TP1 {fmt(lv['tp1'])} ({lv['tp1_pct']:.1f}%, {lv['tp1_src']}) — whole position"
        grade = "A+" if score >= 70 else "A"
        sigs = "\n".join(f"• {s}" for s in sd["signals"][:6])
        res = f"\n(Old resistance stop: {fmt(lv['res_stop'])})" if lv["res_stop"] else ""
        send_telegram(
            f"🔻 SHORT SETUP — {coin} | {grade} | score {score}/100\n"
            f"24h: {chg:+.1f}% | peak {sd['hours_since_peak']}h ago ({sd['drop_from_peak']:+.1f}%)\n"
            f"Entry ~{fmt(lv['entry'])}\n"
            f"Stop {fmt(lv['stop'])} (+{lv['risk_pct']:.1f}%, 1.5x ATR)\n"
            f"{tp_lines}\n"
            f"Exit within {sd['exit_window']} — bounce risk {sd['bounce_risk']}\n"
            f"Funding {cand['funding']*100:.4f}% | OI ${cand['oi_usd'] / 1e6:.2f}M"
            + (f" ({cand['oi_chg_1h_pct']:+.1f}% 1h)" if cand.get("oi_chg_1h_pct") is not None else "")
            + f" | {btc['note']}\n"
            f"{sigs}{res}\n"
            f"{size_line}\n"
            f"{footer}"
        )
        state["alerted_today"].append(coin)
        trade = {
            "coin": coin, "score": score, "entry": lv["entry"], "stop": lv["stop"],
            "tp1": lv["tp1"], "tp2": lv.get("tp2"), "stop0": lv["stop"], "entry_ms": int(time.time() * 1000),
            "entry_time": now_utc().isoformat(), "change_24h": round(chg, 2),
            "risk_usd": sz["risk_usd"], "notional": sz["notional"], "leverage": sz["lev"],
            **oi_fields(cand),
        }
        if order_error:
            trade["order_error"] = order_error
        if live:
            trade.update(live=True, size=live["size"], network=live["network"])
        state["open"].append(trade)
        open_coins.add(coin)
        bot_open += 1
        save_state(state)  # record a live position straight away

    # 4. Daily tally at 21:00 Dublin (or first run after, if a run was delayed)
    if local_now.hour >= TALLY_HOUR_LOCAL and state.get("last_tally_date") != today:
        send_telegram(tally_message(state))
        state["last_tally_date"] = today

    save_state(state)


if __name__ == "__main__":
    main()
