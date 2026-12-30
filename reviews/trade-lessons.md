# Trade lessons

A note on every trade, winners and losers: what happened and why. **Rules stay unchanged until the weekly review**, so we judge
them on a week of trades rather than one loss. First review: **Saturday 14 November 2026** (covering 6–13 Nov).

## Review — 9 Dec 2026: why the pot fell from about $31 to $18 (1–9 Dec)

**The result:** 18 live trades closed from 1 Dec 15:35 to 9 Dec. **2 won at their targets (USELESS +2.19R, ZK
+1.48R), 4 were small 24h exits, and 12 were stopped: −8.2R, −$12.90.** RUNE is still open. At 10% risk per trade,
12 stops in 18 trades takes about 40% off the pot.

**Are the signals wrong? No: the live bot isn't trading the signals the backtest tests.**
- A fresh backtest to 9 Dec with today's exact rules shows **+11.5R over the last 30 days and +3.8R over the last 14**
  (130 days in all: +26.4R). From 1 Dec 16:00 it takes 15 trades for **+5.5R**. Live took 18 for **−8.2R**.
- **Trade by trade:** 9 of the live trades match backtest trades (USELESS, ZK, INIT, ZEC 4 Dec, ALGO 5 Dec, ZETA 7 Dec,
  LINEA, PONS, ACE), with similar results.
- **The other 9 live trades were never signalled by the backtest: PNUT, ALGO 3 Dec, STRK, ZEC 3 Dec, ZETA 5 Dec,
  ZETA 6 Dec, FARTCOIN, FOGO and XMR. 8 of the 9 were stopped.** That's about −8R, which accounts for the whole loss.
- **Why:** the live scan runs every 5 minutes and scores a **half-finished hourly candle**.
  - A dip mid-hour can briefly put the coin 2% below its peak, and a few minutes of data can flatter the score.
  - The bot shorts the dip. Then the hour closes back up, and the setup never existed on a finished candle.
  - The backtest only ever looks at finished hourly candles, so it never takes these trades.
  - Most of the stops came 1–4 hours after a mid-hour entry (ZETA 19:31, ALGO 09:10, FARTCOIN 03:46, ZEC 17:51).
- **Market:** BTC fell 11–14% in 24h on 3–5 Dec, then bounced 7% on 6–7 Dec. The coins we shorted were pumping
  against that: ZETA rose 64–84% in the 24h after our stops. Shorting pumped alts is hardest when money rotates into
  a few of them. The backtest's weekly results show bad weeks before (weeks 38–40 lost 7.7R in a row), but **this
  fortnight wasn't one of them on finished candles.**

**Grokbot's three fixes, backtested** (130 days; last 30 days in brackets):

| Rules | Trades | Win % | Total R | Avg R per trade | Worst run |
|---|---|---|---|---|---|
| Live now (max 3) | 131 | 55% | +26.4 (+11.5) | +0.20 | −10.5 |
| 24h no re-short after a stop | 127 | 55% | +25.5 (+12.1) | +0.20 | −10.5 |
| Max 2 open | 103 | 59% | +28.4 (+9.8) | +0.28 | −8.5 |
| No entries after 2 stops in a day | 120 | 53% | +20.7 (+10.0) | +0.17 | −8.7 |
| All three together | 97 | 59% | +26.4 (+11.6) | +0.27 | −7.1 |
| Max 1 open | 61 | 66% | +26.1 (+6.9) | +0.43 | **−2.8** |
| Old targets (before 1 Dec), max 3 | 139 | 59% | +8.2 (+2.9) | +0.06 | −11.3 |
| Score 60+ | 93 | 56% | +22.3 (+20.9) | +0.24 | −10.3 |

- **The cooldown** makes no real difference. **Max 2** helps a little. **The 2-stops daily brake** costs 5.7R: it
  blocks the winners that come after bad mornings. All three together match today's profit with a shallower worst run.
- **None of Grokbot's fixes would have prevented this fortnight,** because the losing trades weren't signals the
  rules were meant to take. The 24h cooldown would have blocked only ZETA's second and third shorts.
- **The new take-profits aren't the cause:** the old targets made less in every window, including the last 14 days
  (−1.2R against +3.8R).
- Score 60+ looks great over the last 30 days but is weaker over the whole period. That smells of luck; not recommended.

**Recommended fixes:**
1. **Score and enter only on finished hourly candles** (the root cause). Ignore the in-progress candle, and only open
   new shorts in the first 10 minutes after each hourly close. That's what the backtest does, so live and backtest
   finally trade the same thing. The 60-minute peak check stays as a safety net.
2. **Max 1 open short.** The same profit over 130 days, with a worst run of −2.8R against −10.5R. With the pot at $18,
   avoiding another deep losing run matters more than ever.
3. **Optional: the 24h no-re-short after a stop.** It's harmless in the backtest and stops a ZETA-style repeat.
4. **Not recommended:** the 2-stops daily brake (costs 5.7R), or going back to the old targets.
5. **Optional: a paper week** to check that live now matches the backtest before risking more of the pot.

**Decision, 9 Dec: Paul approved fixes 1 and 2** (finished candles with a 10-minute entry window, and max 1 open
short). Checked against the 19 live entries since 1 Dec, the fixed code takes **none of the 9 mid-hour trades** that
weren't backtest signals. The trades the backtest does signal appear at the next hourly close, as in the backtest.
RUNE (open) holds the one slot until it closes. Judge at the 12 Dec review: live and backtest trades should now match.

## Bot disabled — 30 Dec 2026, 11:15 UTC (Paul: "it is clearly not going to plan")

- Paul switched the bot off after three stop-outs in a row. The GitHub workflow is disabled (`gh workflow disable short-alert.yml`), so cron-job.org's triggers no longer start a run. The 11:17 UTC trigger started nothing.
- Nothing was open at shutdown. The pot was **$14.72**.
- The last three trades all hit their stops:
  - **FOGO** (score 55): shorted at 0.00134 on 28 Dec 20:01, stopped at 0.001453 on 29 Dec 12:50. **−1.04R, −$1.18.**
  - **BANANA** (score 58): shorted at 3.2243 on 29 Dec 14:01, stopped at 3.6386 at 19:10. The fill was well past the 3.5467 stop. **−1.29R, −$1.67.**
  - **ZEC** (score 63): shorted at 865.28 on 30 Dec 00:01, stopped at 910.57 at 05:15. **−1.07R, −$0.92.**
- Lesson: in all three the pump kept going through the stop within 5–17 hours. The backtest's edge (+25R over 130 days) hasn't shown up live: since 1 Dec the live record is clearly negative.
- To switch it back on: `gh workflow enable short-alert.yml`. The keys still expire on 2027-02-04.

## Check — 29 Dec 2026: should we drop the 24h exit? (Paul: "it only leads to losses, the token usually drops after it")

**Live:** the 24h exit has closed 12 live trades for **+1.83R, and 8 of them won**. The losses come from the stops (26 trades, −27.6R).
If those 12 had been held on, with the same stop and target:

| Held on for | Total for the 12 | Hit target | Hit stop |
|---|---|---|---|
| 0h (the 24h exit) | **+1.83R** | — | — |
| +24h | +0.21R | 5 | 5 |
| +48h | −0.11R | 5 | 5 |
| +72h | +0.51R | 5 | 5 |

LIT and PUMP, the two recent 24h losses, would both have gone on to hit their full stops (−1.00R each).

**Backtest, 130 days, max 1, same entry window for every hold:**

| Exit after | Trades | Total | Worst run | Last 30 days |
|---|---|---|---|---|
| 12h | 81 | +13.7R | −4.8R | +5.7R |
| **24h (live)** | 62 | **+25.2R** | **−2.8R** | +4.2R |
| 36h | 55 | +17.2R | −3.0R | −1.0R |
| 48h | 50 | +22.8R | −3.0R | +0.3R |
| 72h | 48 | +19.1R | −3.0R | +0.1R |
| 120h (no real limit) | 43 | +22.5R | −3.0R | +2.7R |

Holding longer turns 24h exits into stops: the stop rate goes from 27% to 42–44%. It also keeps the one slot busy,
so fewer trades get taken. **Recommendation: keep the 24h exit.** It wasn't changed. Waiting for Paul's call.

## Check — 22 Dec 2026: were we better off under the old method? (covers the missed 19 Dec review)

**Live trades since the 9 Dec fix:**
- **LIT** (15 Dec 23:01, score 63): went nowhere, and the 24h exit closed it at **−0.87R, −$1.11**. The backtest took
  the same trade, at −0.85R.
- **PUMP** (17 Dec 06:01, score 56): same story, the 24h exit closed it at **−0.41R, −$0.40**. The backtest took PUMP
  an hour later, at −0.64R.
- With SUSHI (+0.80R), that's **3 trades, −0.48R, −$0.91**. The pot went from $18.40 to $18.51 after RUNE closed.

**Old method against new, live:** under the old method (mid-hour scoring, max 3), 1–9 Dec lost **−8.2R
(−$12.90) on 18 trades**. Since the fix, live has lost −0.48R on 3. **The old method was not better.** Its extra trades
were the ones that lost.

**Old method against new, backtest (130 days to 22 Dec 22:00):**

| Rules | Trades | Total | Worst run | Last 30 days | Last 14 days |
|---|---|---|---|---|---|
| Max 3, new targets | 137 | +27.8R | −10.5R | +6.8R | +2.2R |
| Max 3, old targets | 145 | +10.5R | −11.2R | +2.3R | +2.8R |
| Max 2, new targets | 108 | +31.4R | −8.5R | +7.3R | +4.0R |
| **Max 1, new targets (live)** | 64 | **+27.2R** | **−2.8R** | +4.2R | +1.6R |
| Max 1, old targets | 72 | +18.3R | −4.2R | +4.5R | +3.6R |

The old targets have done slightly better over the last 14 days, but they're far behind over 130 days. Keep the new
targets.

**What actually cost us: the funding filter.** Since 9 Dec, the backtest on the live rules makes **+1.51R**; live
made −0.48R. The difference is the funding filter (skip a short when hourly funding is below −0.02%/h). It blocked
**BABY** (11 Dec, −0.40%/h) and **NOT** (17 Dec, −0.50%/h). The backtest ignores funding, and both hit TP1 + TP2.
Even after paying funding they'd have made **+1.40R and +1.69R**.

Over 130 days, with real hourly funding history (backtest/funding_study.py):

| Rules | Trades | R before funding | R after funding | Worst run | Last 30 days (after funding) |
|---|---|---|---|---|---|
| Max 1, no funding filter | 64 | +27.2R | **+25.5R** | −2.8R | +3.0R |
| **Max 1 + funding filter (live)** | 59 | +20.7R | **+20.8R** | −3.1R | +0.4R |
| Max 3, no funding filter | 137 | +27.8R | +25.0R | −10.4R | +4.5R |
| Max 3 + funding filter | 125 | +19.2R | +19.5R | −10.7R | +2.6R |

- **The filter blocked 18 trades over 130 days. 13 of them won. Together they made +7.9R even after paying funding.**
  Coins with heavily negative funding are often crowded shorts on a pumped coin, and that pump tends to fade.
- Funding at the −0.5%/h cap costs a short about 12% of the position a day. But these trades usually hit their
  targets within hours, so the funding paid was small (NOT: 1.6% over 4h).
- **Recommendation:** remove the funding filter. With max 1, that's worth about **+4.7R over 130 days**, with no
  deeper losing run. **Not changed yet: waiting for Paul's OK.**

## Check — 15 Dec 2026: no trade since 11 Dec. Are the rules too strict?

**No error found: the live bot is doing what the backtest does.** With today's rules, the backtest found only one
setup from 11 Dec 09:00 to 14 Dec 10:00: **BABY** (11 Dec 09:00, +1.74R). Live skipped it on negative funding
(−0.28%/h), which the backtest doesn't model. The last 24h can't be judged yet. The live near-miss log agrees: the best
scorers (LIT 68, VVV 68, HEMI 63, TAO 60, ETHFI 58) were all still within an hour of their peak or less than 2% below it.

| Rules (130 days to 15 Dec) | Trades | Total | Worst run | Last 30 days | Extra trades 11–14 Dec |
|---|---|---|---|---|---|
| **Live now (max 1)** | 62 | **+28.2R** | **−2.8R** | +7.1R | — |
| Score 50+ | 79 | +27.3R | −3.8R | +9.6R | none |
| Drop 1% from peak (not 2%) | 71 | +27.6R | −4.1R | +9.7R | none |
| Peak any age (drop 2%) | 74 | +27.3R | −4.9R | +14.0R | INIT +2.11R |
| Peak any age, drop 1% | 84 | +30.2R | −6.4R | +16.0R | INIT +2.11R |
| Score 50 + drop 1% | 86 | +32.0R | −5.1R | +10.0R | KAS +1.01R |
| No BTC filter | 114 | +30.7R | −6.8R | +10.0R | CASHCAT +0.65R |
| No BTC filter, max 3 | 278 | +36.2R | −19.2R | +17.5R | CASHCAT, LIT (+1.73R both) |

**Verdict:** loosening any one rule adds at most about 2R over 130 days and roughly doubles the worst losing run.
Dropping the BTC filter with max 3 makes the most (+36R), but with a −19R losing run, which would wipe out a $20 pot at
10% risk per trade. The quiet spell is the market, not a mistake: on the live rules the backtest makes 62 trades in 130 days,
about one every two days, so a few quiet days is normal. **No change.** The roll-over rule ("peak any age") is the one to
watch: it's ahead over the last 30 days. Check it again at the 19 Dec review.

## Review — 12 Dec 2026: the first days on finished candles and max 1 open short (9–12 Dec)

**The result:** the pot went from $18.40 (9 Dec) to **$20.03 (+9%)**. RUNE made +$1.02 and SUSHI about +$0.60.
There were no losses.

**Does live now match the backtest? Yes.**
- From 9 Dec 11:00 the backtest (max 1) took two trades: **SUSHI** at 10 Dec 09:00 and **BABY** at 11 Dec 09:00.
- Live took **SUSHI at 09:01 the same hour, for +0.80R; the backtest made +0.78R.**
- Live blocked **BABY** on its funding of **−0.28%/h**. The backtest doesn't model funding. At that rate a short pays
  about 6.8% of the position over 24h, which would have taken most of BABY's +1.74R, so the filter did its job.
- There have been **no mid-hour entries** since the fix. The trades that caused the 1–9 Dec losses are gone.

**Backtest to 12 Dec 15:00 (130 days, 177 coins):**

| Rules | Trades | Total R | Worst run | Last 30 days | Last 14 days |
|---|---|---|---|---|---|
| **Max 1 open (live)** | 62 | **+28.2R** | **−2.8R** | +8.0R | +7.2R (8 trades, 0 stops) |
| Max 3 open | 131 | +29.1R | −10.5R | +14.1R | +10.1R |
| Max 3, old targets | 139 | +10.1R | −11.3R | +3.9R | +3.9R |
| Score 60+ (max 3) | 94 | +25.5R | −10.3R | +21.5R | +16.4R |
| Score 60+ and max 1 | 46 | +13.4R | −6.1R | +8.6R | +5.0R |

- **Max 1: keep it.** It makes almost the same total as max 3 (+28.2R against +29.1R), with a worst losing run of
  −2.8R against −10.5R. Since 1 Dec 16:00, max 3 made +9.8R (18 trades, 5 stops) and max 1 made +7.0R (7 trades,
  0 stops). Max 3 needs the pot to survive the −10R runs, and on $20 it can't comfortably do that.
- **The new targets: keep them.** They're ahead of the old ones over every period: +29.1R against +10.1R.
- **Score 55: keep it.** A 60+ floor has been better over the last 30 days, but it's worse over 130 days. With max 1
  it would halve the total (+13.4R against +28.2R), because the 55–59 setups keep the slot busy with winners. The 0-for-4
  record on score-55 trades from 1–4 Dec was mid-hour entries, which the fix has removed.
- **The 60-minute peak-age rule:** it hasn't blocked anything since the fix. The blocked-setup log from before 9 Dec
  is mid-hour entries followed with the old stops, so it isn't a fair test. Keep the rule and judge it next week.
- **Clusters:** with max 1, the bot can't pile into several shorts at the same moment any more.

**Bug fixed:** live closes found no fill if the exchange hadn't recorded it yet, and were saved as $0.00 (SUSHI).
The bot now retries for about 10 seconds, then estimates the P&L from the price. SUSHI's record is corrected.

**Decision: no rule changes.** Next review: Saturday 19 Dec.

## Live trade notes after the 9 Dec fix (finished candles, max 1 open short)

- **RUNE** (opened 8 Dec 13:01 under the old code, score 58): closed 9 Dec 11:55 at 0.45928, **+0.95R, +$1.02**. It
  closed on the exchange before TP1 (0.4438) rather than by the bot's stop, targets or 24h exit, so the state shows
  "CLOSED". It went the right way: down 4.4% from entry.
- **SUSHI** (10 Dec 09:01, score 61, the first entry on the new code): it opened in the 10-minute window after an
  hourly close, as designed. It never reached TP1 (0.12024) or the stop, and the 24h exit on 11 Dec 09:01 closed it at
  0.12474, 4.3% below entry. **+0.80R, about +$0.60** (the pot went from $19.43 to $20.03). The bot first saved it as
  $0.00 because the closing fill hadn't shown up yet. Fixed 12 Dec: it now retries, and if the fill never appears it
  estimates the P&L from the price.
- **XTEN** (10 Dec 14:01, +2.14R) and **HEMI** (11 Dec 07:01, +1.43R) in the blocked-setup log were blocked by the
  roll-over rule (peak under 1h old), which the backtest also rejects. They were **not** blocked by max 1.
- **12 Dec 08:05 UTC:** one run hit a Hyperliquid 504 timeout during Hyperliquid's scheduled network upgrade. The
  next run at 08:10 was normal. Nothing was open, so nothing was at risk.

## After the stop: where did stopped coins go in the next 24h? (4 Dec, at Paul's request)
Every stopped trade from 6 Nov to 4 Dec (22: 18 live, 4 paper), checked on 5-minute candles (hourly before 13 Nov).

| Stop | Exit (UTC) | 24h later vs entry | If held with no stop | Highest in those 24h | Back below entry? |
|---|---|---|---|---|---|
| W (paper) | 6 Nov 14:40 | −3.2% | +1.54R | +4.7% | after ~4h |
| MET | 7 Nov 13:05 | +3.1% | −1.17R | +14.1% | never |
| BIO | 9 Nov 13:55 | −1.0% | +0.42R | +2.9% | after ~2h |
| USUAL | 9 Nov 15:35 | +0.9% | −0.38R | +2.7% | after ~2h |
| SOPH (paper) | 13 Nov 07:20 | +9.1% | −1.47R | +43.6% | after 0.8h |
| MEGA | 15 Nov 09:40 | +4.1% | −0.99R | +5.6% | after ~17h |
| VVV | 15 Nov 23:05 | +2.5% | −0.56R | +5.5% | after ~2h |
| CASHCAT | 16 Nov 09:35 | +5.5% | −0.60R | +17.6% | never |
| HMSTR (paper) | 17 Nov 12:15 | +3.5% | −0.84R | +4.9% | after 12.8h |
| ETHFI | 22 Nov 13:55 | +8.2% | −1.98R | +8.9% | never |
| JTO | 23 Nov 14:01 | +1.3% | −0.21R | +12.1% | after 13.1h |
| NEAR | 23 Nov 14:01 | −4.0% | +0.97R | +9.3% | after 6.5h |
| XTEN | 27 Nov 18:01 | −3.9% | +0.44R | +6.0% | after 1.0h |
| CASHCAT | 30 Nov 01:50 | +23.8% | −4.12R | +39.1% | never |
| CASHCAT | 30 Nov 02:45 | +18.3% | −3.40R | +32.3% | after 12.2h |
| USELESS | 30 Nov 23:05 | +18.0% | −4.12R | +24.0% | never |
| MET | 1 Dec 03:10 | +1.1% | −0.27R | +4.4% | after 4.0h |
| PNUT | 2 Dec 14:05 | −3.1% | +0.74R | +2.3% | after 0.2h |
| ALGO | 3 Dec 11:55 | +12.4% | −1.39R | +19.8% | never |
| STRK | 3 Dec 13:01 | +6.5% | −1.14R | +35.8% | after 15.5h |
| ZEC | 3 Dec 21:20 | +4.1% (16h so far) | −0.63R | +10.1% | after 10.9h |
| INIT | 4 Dec 10:50 | −1.3% (3h so far) | +0.25R | +8.6% | after 1.7h |

- **Most stops were right to close.** 24h later, only 6 of 22 were below our entry (W, BIO, NEAR, XTEN, PNUT and so
  far INIT). The other 16 were still above it, by a median of about +4%.
- **Holding with no stop would have been worse in the cases that matter.** Overall it would have lost about −18.9R
  against about −23.2R for the stops. But that small saving comes with CASHCAT and USELESS losing about 4R each, and
  SOPH and STRK spiking 36–44% above entry along the way. On a 3x position, those spikes risk liquidation. **The stop
  is doing its job.**
- **16 of 22 dipped back below our entry at some point within 24h,** but often only briefly and only just below it.
  Re-shorting after a stop isn't obviously worth it. If it's tested, it should be a proper backtest, not a reading of
  this table.
- **The real "right idea, bad timing" cases** were W, NEAR, XTEN, PNUT and BIO: 5 of 22. XTEN and PNUT were both
  shorted soon after the peak, which the 60-minute fix now blocks.

### ZEC and INIT, 3–4 Dec (both after the 60-minute peak fix)
| Coin | Entry → exit (UTC) | Score | TP1 R | Result |
|---|---|---|---|---|
| ZEC | 3 Dec 17:51 → 21:20 | 55 | 1.54 | **Stop, −1.02R, −$2.36** |
| INIT | 4 Dec 00:45 → 10:50 | 55 | 1.73 (one TP, too small to split) | **Stop, −1.07R, −$1.01** |

- **ZEC:** a large coin, up 13% in 24h. It spiked 10% above our entry after the stop and was back below it 11h later.
- **INIT:** up 16% in 24h. It was stopped and then fell back below our entry within 2h.
- **Both scored exactly 55**, the minimum. That's worth checking at the review: since 1 Dec, the score-55 trades
  (PNUT, ALGO, ZEC, INIT) are 0 for 4.

## Live trade notes on the new targets (from 1 Dec 15:35)
| Coin | Entry → exit (UTC) | Score | Real peak age | TP1 / TP2 R | Best R | Result |
|---|---|---|---|---|---|---|
| PNUT | 2 Dec 13:01 → 14:05 | 55 | 51 min | 1.50 / 2.49 | 0.21 | **Stop, −1.10R, −$1.08** |
| USELESS | 2 Dec 21:01 → 3 Dec 12:15 | 65 | 21 min | 1.87 / 2.50 | 2.71 | TP1 + TP2, **+2.19R, +$2.47** |
| ALGO | 3 Dec 09:10 → 11:55 | 55 | 26 min | 1.50 / 2.25 | 0.44 | **Stop, −1.07R, −$2.90** |
| STRK | 3 Dec 12:01 → 13:01 | 58 | 6 min | 1.96 / 2.50 | 0.54 | **Stop, −1.08R, −$2.11** |

- **USELESS shows what the new targets are for.** It reached 2.71R and banked +2.19R, the biggest R of any live trade.
  Under the old targets it would have closed at about +1R. Six hours later it was 11.5% below our entry.
- **ALGO and STRK were the fast second spike again.** Both pumped hard after our stops: ALGO went +20% and STRK +24%
  above our entries, and they're now +33% and +47% in 24h. PNUT was stopped and then drifted back below entry.
- **New finding: the "peak at least 1h old" rule is often minutes, not an hour.**
  - The bot counts hours on hourly candles. A peak at 11:50 sits in the 11:00 candle, so at 12:01 the bot sees it as
    "1h ago". STRK was shorted 6 minutes after its real peak, USELESS 21 minutes after and ALGO 26 minutes after.
  - The backtest enters at hourly closes, so its peaks are always 60+ minutes old. **Live isn't trading the rule the
    backtest tested.**
  - Across the 30 live trades since 18 Nov (checked on 5-minute candles): 14 came less than 60 minutes after the real
    peak. 7 won, and together they made −0.21R. The 16 that came 60+ minutes after won 11 times and made +2.11R. It's
    a small sample, but it fits the fast-second-spike losses (STRK, CASHCAT, ALGO, PNUT).
  - **Fixed on 3 Dec at Paul's request** (`MIN_MINUTES_SINCE_PEAK = 60`). When the hourly count says the peak is
    under 2h old, the bot now finds the peak on 5-minute candles and blocks the trade until 60 real minutes have passed.
    Checked on past entries: STRK (6 min), ALGO (21), PNUT (51) and both USELESS trades (21) would have waited; SKY
    (146) would still have traded. One of the blocked trades, USELESS on 2 Dec, won +2.19R. It may still have
    qualified later, once 60 minutes had passed. Blocked setups go to the blocked-setup log, so the reviews can check
    what the rule cost.

## Take-profit review — 1 Dec 2026 (trades 29 Nov–1 Dec, plus a TP study at Paul's request)

**Paul's question:** one losing trade seems to cost more than a couple of winners make. Are the take-profits right, and
do they take support and resistance into account?

**Short answer: Paul is right. The targets are too close.** The stop is fine; the targets give back most of the move.

**The live numbers, 18 Nov–1 Dec (26 trades on the 2% rule):**
- TP1 was hit 16 times and TP2 10 times. 8 trades were full stops; 2 were flat 24h exits.
- **Average winner +0.69R (+$1.18). Average stop −1.08R (−$2.57).** One stop wipes out about two winners in dollars.
- With wins that small, the bot needs to win 61% of trades just to break even. It won 62%, so: **+2.96R but −$0.75**
  in all. The dollar figure is worse than the R because the biggest stops (22–23 Nov) came when the pot, and so the
  risk per trade, was largest.
- Even the TP1 + TP2 winners averaged only +0.90R. With half closed at TP1 and half at TP2, the best a trade usually
  made was about 0.8–1.0R.

**Why the targets are close:**
- **They do use support zones already.** TP1 is the first strong support (24h low, pivot S1–S3, Fib 38–79%, swing
  lows, VWAP) at least 0.75× the stop distance below entry, and TP2 is the next one.
- **But the 0.75R floor is measured before the stop is widened** to 2% above the peak. Measured against the real
  stop, TP1 sat at a median of **0.6R** in live trades (0.77R in the backtest), and TP2 at about 1.1R.
- **A freshly pumped coin falls straight through nearby supports.** After most winners, price was another 5–12% lower
  six hours after we'd closed (FOGO −12%, 2Z −4.5%, and the 24–28 Nov winners 8–10%).
- **Resistance is already handled.** The stop sits 2% above the pump peak, the main resistance. Winners rarely come
  near it: in the backtest, half never went more than 0.29R against us, and 80% stayed within 0.61R. Tightening the
  stop was tested before (1% above the peak) and did worse.

**Backtest: 125 days to 1 Dec, 177 coins, same entries, only the exits changed** (R after fees, max 3 open):

| Exits | Trades | Win % | Avg win | Avg loss | TP1 hit | Total R | Worst run |
|---|---|---|---|---|---|---|---|
| **Live now** (support TP1 ≥ 0.75R before widening; half at TP1, half at TP2) | 122 | 58% | +0.73 | −0.89 | 54% | **+6.4** | −11.6 |
| All out at TP1 | 129 | 60% | +0.69 | −0.87 | 56% | +8.2 | −11.3 |
| Support TP1 ≥ 1R, TP2 ≥ 2R (real stop) | 118 | 54% | +0.93 | −0.86 | 34% | +12.6 | −12.2 |
| Support TP1 ≥ 1.25R, TP2 ≥ 2R | 118 | 54% | +1.01 | −0.86 | 31% | +18.1 | −11.3 |
| **Support TP1 ≥ 1.5R, TP2 ≥ 2.5R** | 118 | 54% | **+1.07** | −0.88 | 27% | **+21.0** | −10.8 |
| No targets: stop or 24h exit | 118 | 53% | +1.15 | −0.87 | — | +22.6 | −11.6 |
| Skip the trade if a strong support is within 0.5R | 48 | 50% | +0.96 | −0.98 | 50% | −0.6 | −8.4 |
| Runner trailing 1R after TP1 | 119 | 58% | +0.78 | −0.89 | 54% | +9.3 | −12.2 |
| No re-short of a coin for 24h after a stop | 119 | 58% | +0.73 | −0.89 | 54% | +5.8 | −11.8 |

- **Is it a fluke of the 24h hold? No.** I re-ran every version with 12h, 18h, 24h, 30h and 36h holds. TP1 ≥ 1.5R /
  TP2 ≥ 2.5R beat the live targets at every one (+14.5R vs +7.1R at 18h, +11.9R vs +0.6R at 30h), and in both halves
  of the period (+6.9R / +14.1R vs +1.4R / +5.0R).
- "No targets" did slightly better at exactly 24h but fell apart at 12h (+0.8R), so it isn't recommended. Keeping
  targets banks half the profit on the way.
- Skipping trades with support just below did worse, not better: pumped coins break those supports.
- **On our own 26 live trades** (replayed on 5-minute candles, stop and entry unchanged): TP1 = 1.5R / TP2 = 2.5R
  would have made **about +10.1R instead of +2.96R, roughly +$11.8 instead of −$0.75**. It would have done worse on
  4 trades: STBL would have been stopped instead of banking TP1, and MNT, GOAT and 2Z would have made a little less. It
  would have done better on 10, mostly by nearly doubling the R on STRK, SYRUP, ETHFI, USUAL, MELANIA, SKY and FOGO. The
  replay ignores stop slippage (about −0.05 to −0.15R per stop in practice), so the true gain is a little smaller.

**What changes if we do this:**
- Fewer trades hit TP1 (about 27% instead of 54%), so **more trades will end on the 24h exit**, and the win rate
  dips from about 58% to 54%.
- In exchange, **the average winner goes from about +0.7R to about +1.1R**, bigger than the average loss. The bot
  no longer needs to win 6 trades in 10.
- Some trades that used to bank a small TP1 and then come back (STBL-type) will become full stops.

**Recommendation:**
- TP1 = the first strong support at least **1.5×** the real stop distance below entry, measured after the stop is
  widened above the peak.
- TP2 = the first strong support at least **2.5×** below. Fall back to exactly 1.5R / 2.5R where there's no support.
- Everything else stays the same: half at TP1, break-even stop after TP1, 24h exit, stop 2% above the peak.
- **Approved by Paul and switched on 1 Dec 2026** (`MIN_TP1_R = 1.5`, `MIN_TP2_R = 2.5` in short_alert.py). The
  live code reproduces the study exactly: +21.0R over the 125 days. Judge it at the 5 Dec and 12 Dec reviews.

### Max open shorts with the new targets (backtest, 1 Dec, at Paul's request)
Same 125 days, the new TP1 ≥ 1.5R / TP2 ≥ 2.5R targets:

| Cap | Trades | Win % | Total R | Avg R per trade | Worst run | 18h / 30h hold |
|---|---|---|---|---|---|---|
| Max 3 (live) | 118 | 54% | +21.0 | +0.18 | −10.8R | +14.5 / +11.9 |
| Max 2 | 94 | 57% | +22.4 | +0.24 | −8.6R | +13.6 / +16.4 |
| Max 1 | 56 | 61% | +19.8 | +0.35 | **−2.8R** | +14.0 / +16.0 |

- **On total R it's a draw.** Reversing the coin order gave max 1 +22.9R and max 3 +20.0R. A random coin order gave
  max 1 +21.3R and max 3 +19.5R. Max 2 swung between +16.2R and +22.4R.
- **The difference is the losing runs:** max 1's worst run was −2.7R to −2.8R in every ordering, against about −11R
  for max 3. At 10% risk per trade, an 11-loss run takes the pot down by about two thirds.
- **Not changed:** Paul decides on the cap.

### Trades since the 28 Nov review: 8 live trades, 4 won, 4 stopped, −2.41R, −$2.05
| Coin | Entry → exit (UTC) | Score | TP1 R | Best R | Result |
|---|---|---|---|---|---|
| MNT | 29 Nov 01:15 → 30 Nov 01:20 | 56 | 0.60 | 0.99 | TP1 + 24h exit, +0.38R, +$0.66 |
| CASHCAT | 29 Nov 21:15 → 30 Nov 01:50 | 58 | 0.93 | 0.61 | **Stop, −1.04R, −$1.54** |
| FOGO | 29 Nov 21:15 → 30 Nov 09:40 | 65 | 0.69 | 0.88 | TP1 + break-even, +0.33R, +$0.64 |
| CASHCAT | 30 Nov 02:01 → 02:45 | 65 | 1.12 | 0.26 | **Stop, −1.06R, −$1.42** |
| PONS | 30 Nov 01:35 → 23:45 | 55 | 1.02 | 1.04 | TP1 + break-even, +0.47R, +$0.63 |
| USELESS | 30 Nov 12:11 → 23:05 | 61 | 1.09 | 0.61 | **Stop, −1.06R, −$1.10** |
| MET | 1 Dec 00:51 → 03:10 | 65 | 1.67 | 0.12 | **Stop, −1.04R, −$1.02** |
| 2Z | 30 Nov 18:01 → 1 Dec 14:40 | 65 | 0.55 | 0.69 | TP1 + TP2, +0.61R, +$1.10 |

- **CASHCAT, twice:**
  - Both times it was 2.6–2.7% off a fresh peak, and both times it pumped again: it was +19% and +16% above our
    entries six hours later.
  - The second short came 4h after the first stop, on a new Dublin day, so the once-a-day rule didn't block it.
  - CASHCAT has now been stopped 3 times (16, 29 and 30 Nov). A 24h or 48h no-re-short rule was tested and didn't
    help overall (+5.8R / +5.1R vs +6.4R), so CASHCAT is just a strong runner, not a rule gap.
- **USELESS:** the same second-wave pump (+16% six hours later). It won on 19 Nov.
- **MET:** stopped by a wick 0.2% past the stop at 03:05. It was back below our entry within hours (−1.2% low). This
  was bad luck on the wick, not a bad short. It's the 4th fast second spike (with XTEN, CASHCAT and SOPH).
- **The four winners all banked TP1 and then gave most of the move back to the targets or the 24h exit:**
  - **FOGO** closed at +0.33R, then fell to 12% below our entry within 6 hours.
  - **MNT** reached 0.99R, just short of TP2 at 1.07R, and closed at +0.38R on the 24h exit.
  - **PONS** hit TP1 at its best point (1.04R), and the rest closed at break-even.
  - These are the trades the take-profit study above is about.
- **Funding:** MNT and 2Z had negative funding (shorts paying) and both won. That's 3 wins and 1 loss on negative
  funding so far; still no pattern.
- **Clusters:** the two 30 Nov stops (CASHCAT, USELESS) came 21 hours apart, so they weren't one move against all
  shorts. Max 3 open shorts cost nothing extra here.

## Weekly review — 28 Nov 2026 (24–28 Nov)

**Rules:**
- Drop at least 2% from a peak at least 1h old; stop at least 2% above the peak.
- Up to 3 open shorts. Paul kept 3 on 24 Nov rather than the 1 that was recommended.
- Live all week. On 24 Nov the day-start pot was reset from $5.86 to $30.02.

**Live: 7 trades. 5 won, 1 flat 24h exit, 1 stop: +3.53R, +$3.51.** The pot went from $30.02 to $33.53 (+11.7%).
- **Winners:** USUAL, BLUR and MELANIA each made about 1R or more; SKY made +0.98R and GOAT +0.34R (TP1, then the 24h
  exit). Six hours after each exit, four of the five were 8–10% below our entry, so the shorts were right.
- **The only stop, XTEN (−1.09R):** a fast second spike. See the note below.
- **No losses came together.** XTEN was stopped while MELANIA was open, but MELANIA went on to TP2.

**Was keeping 3 open shorts right this week? Yes.**
- With a limit of 1, the bot would have skipped USUAL, BLUR, XPL, XTEN and SKY.
- It would have kept +1.41R (+$1.88), against the +3.53R (+$3.51) it actually made. The extra slots added +2.1R.
- The 22–23 Nov losses show the other side: when shorts lose together, more slots cost more. The backtest still
  favours 1 (+14.4R against +8.8R over 120 days), but this week favours 3. Keep watching.

**Blocked-setup log, 24–28 Nov:** 10 setups scored 55+ but were blocked by the rolled-over rule. Together they made
+0.38R.
- The 3 that a 1% rule would have taken made **−0.29R** (1 of 3 won), so the 2% rule cost nothing this week.
- The 7 blocked by any rule (peak under 1h old, or less than 1% off it) made +0.67R.
- Three high scorers on 25 Nov at 23:00 (MINA 73, RUNE 73, VVV 63) would all have been stopped.

**Funding and OI:**
- SKY had strongly **negative** funding (−0.016%/h, so shorts were paying) and still won.
- That's the second negative-funding case after CASHCAT (lost, 16 Nov). One win and one loss is no pattern.

**What it means:**
- Across the two live weeks on the 2% rule (18–28 Nov), the bot has made 18 trades: 13 won, 1 flat and 4 stopped,
  **+6.4R** in total.
- Outside the 22–23 Nov BTC spike, only XTEN was stopped.
- The rules are working. **No change recommended.**

**Note on my own figures:** when I check a trade, the hourly candle containing the entry can include highs reached
*after* entry. That made XTEN's peak look minutes old. The bot's own check was right: the peak was 1h+ old. Peak ages
and drops in these notes are approximate for entries late in an hour.

Next review: **Saturday 5 Dec.** Check:
- whether losses come in clusters (the case for max 1 open short);
- negative funding at entry;
- fast second spikes (XTEN, CASHCAT, SOPH).

## Weekly review — 21 Nov 2026, written late on 24 Nov (17–23 Nov)

**Rules this week:**
- Drop at least 2% from a peak at least 1h old; stop at least 2% above the peak.
- Live from 17 Nov 23:35, after the paper week was cut short.

**Live: 11 trades, 8 won, +2.84R but −$2.21.**
- **18–21 Nov:** the 2% rule worked. 8 trades, 8 winners, +5.17R, +$12.34. Every one reached TP1, and none was stopped.
- **22–23 Nov:** 3 stops (ETHFI, JTO, NEAR) and one break-even (STBL), −2.33R, −$12.55.
  - All four were open while **BTC rose 59k → 61.6k (22 Nov) and then 61.3k → 64.6k in two hours (23 Nov 13:00–14:00)**.
  - JTO and NEAR were stopped at the same minute (14:01). STBL had already hit TP1, so the break-even stop saved it.
    STBL then ran +17%.
- **Why R is positive but dollars negative:** the winners averaged +0.65R, while the losers were −1.1R each. The stops
  also came when each trade risked more ($2.9–$5.2, against $1.4–$3.0 for most winners).

**Paper:** RUNE +0.71R (TP1 + TP2) and SOPH −0.04R (24h exit).

**Blocked-setup log, 16–23 Nov:** 39 setups scored 55+ but were blocked by the rolled-over rule. These figures don't
apply the slot or risk limits.

| Group | Setups | Won | Total R |
|---|---|---|---|
| Drop 1–2%, peak 1h+ (the 1% rule would have taken these) | 17 | 10 | +4.47 |
| — before 22 Nov | 12 | 9 | +7.12 |
| — 22 Nov on | 5 | 1 | −2.65 |
| — peak under 2h old | 8 | 4 | +1.99 |
| — peak 2h+ old | 9 | 6 | +2.48 |
| Under 1% drop, or peak under 1h old (blocked by any rule) | 22 | 10 | +0.91 |

- **What it means:** the 1% rule would have added about +4.5R this week. All of that came in the good stretch, and it
  would have lost too on 22–23 Nov.
- **No sign this week of the fresh-peak weakness:** the peak-under-2h group made +2.0R. This week doesn't repeat the
  backtest finding (−4.9R on 40 such trades), so the fresh-peak filter idea from 15 Nov stays unproven.

**Main lesson: the losses came from BTC, not from the drop rule.**
- The BTC filter only blocks *new* shorts while BTC is above a rising 4h EMA. It does nothing for shorts already
  open, and with up to 3 open shorts, one BTC spike can stop all of them at once (JTO and NEAR at 14:01 on 23 Nov).
- Repeat coins went both ways: ETHFI won on 19 Nov and was stopped on 22 Nov; SOPH, VVV and MEGA have also come back.
  There's no pattern yet.

**Recommendations, for Paul to decide (nothing changed yet):**
1. **Keep the 2% rule.** 8 of 8 won outside the BTC spike, and the 1% rule's extra trades would also have lost in it.
   The case for 1% is the +4.5R in the blocked log. The case against is the three live losses on 15–16 Nov.
2. **Backtest two ways to handle a BTC spike while shorts are open:**
   - **(a)** a maximum of 2 open shorts instead of 3 (the backtest already models slots);
   - **(b)** close open shorts, or move their stops to break-even, when BTC rises 2%+ within an hour.

   Only switch if the backtest shows a gain in both halves.
3. **Funding and OI:** nothing stood out this week. STBL at the 1.1M OI level and NEAR at 96M OI both lost to the same
   BTC move.

Next review: **Saturday 28 Nov.**

### Backtest of the BTC-spike protections (24 Nov, at Paul's request)
Fresh data, 27 Jul–24 Nov 2026 (120 days, 177 coins), live rules (2% drop, stop 2% above the peak). Full table:
[backtest/results.md](../backtest/results.md).

| Rules | Trades | Total R | Worst run | 1st / 2nd half |
|---|---|---|---|---|
| Live (3 open shorts max) | 117 | +8.8 | −11.6R | +1.9 / +6.9 |
| **Max 1 open short** | 60 | **+14.4** | **−4.2R** | +6.6 / +7.8 |
| Max 2 open shorts | 97 | +8.5 | −11.1R | +0.1 / +8.4 |
| Close shorts if BTC +2% in 1h | 117 | +8.8 | −11.6R | no change: never fired |
| Close shorts if BTC +1.5% in 1h | 117 | +8.6 | −11.7R | fired twice |
| BTC +2%: break-even if winning, else close | 117 | +8.8 | −11.6R | no change: never fired |

- **Max 1 open short is the clear winner.** It gives more total R, about a third of the worst run, and gains in both
  halves.
  - **Robustness check:** when several coins set up in the same hour, the backtest has to pick one. I reran it with
    three different picking orders. Max 1 still won every time:
    - total +14.4 / +13.3 / +10.0R, against +8.8 / +8.4 / +9.2R for the live rules;
    - worst run −4.2 / −2.6 / −5.2R, against −11.6 / −13.2 / −12.3R.
  - **Why it helps:** when several alts set up together, it's usually one broad alt or BTC move, and the extra shorts
    tend to lose together, as on 22–23 Nov.
- **Max 2 is no better than 3** (+8.5R, and down to +3.1R in one ordering).
- **A BTC-spike exit can't be judged on hourly candles.** BTC rose 2%+ within an hour only 12 times in 128 days. When
  the spike and the coin's stop fall in the same hour, the backtest counts the stop first, so the exit almost never
  fires. Testing it properly would need 5-minute data, and Hyperliquid only gives about 17 days of that. Leave it.
- **Trade-off:** max 1 takes about half as many trades. At 10% risk per trade, the extra R comes from skipping the
  shorts that lose together, not from more trades.
- **Caveat:** the backtest uses hourly candles, while the live bot scans every 5 minutes. It didn't take the live
  ETHFI, JTO or NEAR trades on 22 Nov (its BTC check, on hourly closes, blocked them), so it can't replay that exact
  day.

**Recommendation:** set `MAX_OPEN_SHORTS = 1`. Paul to decide; not changed yet.

## Weekly review — 14 Nov 2026 (6–14 Nov)

**Paul's concern:** the 3% rolled-over rule is stopping almost every trade. **The data agrees.**
- **Bot trades since the rule went in (9 Nov 16:37):** only 2 in 5 days, both SOPH and both paper (live was
  paused 11–14 Nov). One reached TP2 (+1.03R), one was stopped (−1.0R).
- **Blocked-setup log:** 27 setups scored 55+ and were stopped only by the 3% rule. The 19 that the old 1% rule
  would have traded won 12 of 19 for **+7.0R** with the old stop, **+7.9R** with the new wider stop. So far the
  3% rule has cost money, not saved it. (The log doesn't apply the open-shorts or risk limits, so the real figure
  would be a bit lower.) By drop size: 1–1.5% +4.6R (7), 1.5–2% +3.9R (7), 2–3% −1.5R (5).
- **Backtest rerun on fresh data** (17 Jul–14 Nov, 120 days):

| Rules | Trades | Win % | Total R | Worst run | 1st / 2nd half | Since 9 Nov |
|---|---|---|---|---|---|---|
| Live: 3% drop, stop 2% above peak | 73 | 66% | +9.4 | −6.0R | +7.5 / +1.9 | 4 trades, +2.2R |
| 2% drop, stop 2% above peak | 110 | 60% | +10.3 | −11.6R | +10.8 / −0.5 | 7 trades, +2.1R |
| 1.5% drop, stop 2% above peak | 131 | 59% | +6.2 | −18.5R | +10.6 / −4.4 | 9 trades, +4.0R |
| 1% drop, stop 2% above peak | 153 | 61% | +16.0 | −18.9R | +17.2 / −1.3 | 11 trades, +6.4R |

- **What it means:** the 3% rule is the steadiest (smallest losing run, both halves positive) but trades about
  once every two days. A 1% drop with the wider stop makes the most R and agrees with the blocked log, but its
  worst losing run is three times deeper. The 1.5% row doing worse than both 1% and 2% shows how noisy these
  numbers are: no version is proven better.
- **Other checks:**
  - Open interest: only 15 blocked setups have it. Rising OI did not go with losses (+4.5R on 5 against +2.1R on 10),
    far too few to use.
  - Break-even after TP1: still fine.
  - Funding near the limit: no new cases.
- **SOPH 13 Nov loser (paper, −1.0R, −$3.05):**
  - **Entry** 07:01 UTC at 0.001483, score 55. Price was 3.9% below the 06:00 high, peak 1h old, so it passed the
    3% rule. Funding was slightly positive and OI was falling (−2.7% in 1h).
  - **Stopped in 20 minutes** at 0.001575.
  - **Then SOPH ran another +40%** (0.00213 by 16:00) on volume about 50× normal. It was a multi-day pumper (it also
    ran on 10 Nov).
  - **Lesson:** a 3% intrahour dip in a coin with accelerating volume is not a top. The 3% rule doesn't protect
    against that.

**Decision (14 Nov, Paul):** change the drop-from-peak rule from 3% to **1%**, keeping the stop at least 2% above the
peak. Paul first picked 2%, then chose 1% because **total profit matters more to him than the depth of a losing
run**. It's the best total in the backtest (+16.0R against +10.3R for 2%), but it has a deeper worst run (−18.9R,
about −$57 at today's sizes). The blocked-setup log keeps running, but now only catches setups less than 1% off the
peak or with a peak under 1h old. Next review: Saturday 21 Nov.

## Live trade notes, 24–28 Nov
| Coin | Entry → exit (UTC) | Score | Peak / drop (approx.) | TP1 R | Best | Result |
|---|---|---|---|---|---|---|
| USUAL | 25 Nov 07:10 → 07:40 | 55 | 1h / −3.2% | 0.83 | 1.29 | TP1 + TP2 in 30 min, +1.06R, +$1.13 |
| GOAT | 25 Nov 07:01 → 26 Nov 07:05 | 60 | 2h / −6.8% | 0.50 | 0.88 | TP1 + 24h exit, +0.34R, +$0.69 |
| BLUR | 25 Nov 20:01 → 26 Nov 14:10 | 55 | 1h / −3.3% | 0.97 | 1.96 | TP1 + TP2, +1.37R, +$2.09 |
| XPL | 25 Nov 20:41 → 26 Nov 20:45 | 60 | 2h / −2.3% | 0.58 | 0.53 | 24h exit, −0.20R, −$0.34 |
| MELANIA | 27 Nov 16:10 → 28 Nov 04:45 | 60 | 1h / −2.2% | 0.56 | 2.03 | TP1 + TP2, +1.07R, +$1.19 |
| XTEN | 27 Nov 17:21 → 18:01 | 58 | 1.2h / −6.3% | 0.61 | 0.11 | **Stop, −1.09R, −$2.44** |
| SKY | 28 Nov 00:51 → 06:55 | 58 | 3h / −3.1% | 0.92 | 1.12 | TP1 + TP2, +0.98R, +$1.19 |

- **BLUR:** the best trade of the week. It was up +31.9% in 24h, the biggest pump of the week. Price was 3.3% off a
  1h-old peak and OI was falling (−1.3% in 1h). It reached 1.96R at best and was 9.7% below entry six hours after the
  exit. BLUR also won on 21 Nov, so it's a repeat winner.
- **USUAL:** reached TP2 within 30 minutes. It lost on 9 Nov, when the old rule shorted it only 1.9% off the peak.
  This time it was 3.2% off.
- **GOAT:**
  - It was 6.8% off the peak, so the stop sat 9.1% away and TP1 was only 0.50R. TP1 filled; then it drifted, and the
    rest closed on the 24h limit.
  - **Same lesson as MELANIA on 19 Nov:** deep drops mean wide stops and small rewards. A small win, but a win.
- **XPL:** a large coin ($24.9M OI, $429k/h volume) that went nowhere in 24h (best 0.53R) and closed flat, −0.20R.
  Large, slow coins have now done this twice (VVV 15 Nov lost).
- **MELANIA:** a clean trade, reaching 2.03R at best. It's another repeat coin; the 19 Nov MELANIA was a flat 24h exit.
- **XTEN, the stop:**
  - **Entry:** 17:21 at 0.16411. The peak (0.1752) was at 16:10, so price was 6.3% off a 1h-old peak and passed the
    rule. The stop was 0.1787 (2% above the peak).
  - **What happened:** it held for 10 minutes, then spiked again. It reached 0.1756 at 17:30, 0.1786 at 17:35 and
    0.1822 at 17:55, and the stop filled at 0.1799 (0.7% slippage). Six hours later it was back at 0.1604, below our
    entry.
  - **Lesson:** a third case of a fast second spike, after SOPH on 13 Nov and CASHCAT on 16 Nov. The stop above the
    peak got hit, and then the short idea came good. A deep drop just after a sharp pump doesn't mean the pump is over.
- **SKY:**
  - **Funding was strongly negative** (−0.016%/h, so shorts were paying) and OI was rising (+1.7% in 1h), the
    opposite of the usual good setup. It still reached TP2 in 6 hours.
  - It was one of the near-misses at score 53 earlier in the day.

## Live on the 2% rule, 18–23 Nov: trade notes
Live trades are listed by close time. Columns:
- **Peak / drop:** how old the peak was at entry, and how far price was below it.
- **TP1 R:** how far TP1 was, in R.
- **Best:** the best point in the trade, in R.

| Coin | Entry → exit (UTC) | Score | Peak / drop | TP1 R | Best | Result |
|---|---|---|---|---|---|---|
| RUNE (paper) | 17 Nov 15:31 → 18 Nov 14:10 | 61 | 2h / −2.0% | 0.64 | 1.12 | TP1 + TP2, +0.71R, +$2.24 |
| MELANIA | 18 Nov 05:01 → 19 Nov 05:05 | 56 | 2h / −8.1% | 0.43 | 0.24 | 24h exit, +0.19R, +$0.57 |
| SOPH (paper) | 18 Nov 09:05 → 19 Nov 09:10 | 60 | under 1h / −6.8% | 1.05 | 0.58 | 24h exit, −0.04R, −$0.08 |
| STRK | 19 Nov 10:01 → 10:50 | 58 | 1h / −2.5% | 0.48 | 0.87 | TP1 + TP2, +0.61R, +$1.42 |
| 2Z | 18 Nov 16:01 → 19 Nov 16:05 | 56 | 2h / −2.6% | 0.65 | 1.42 | TP1 + 24h exit, +0.89R, +$1.27 |
| SYRUP | 19 Nov 16:06 → 17:05 | 55 | 1h / −4.8% | 0.37 | 0.64 | TP1 + TP2, +0.45R, +$0.94 |
| ETHFI | 19 Nov 05:50 → 20:35 | 63 | 2h / −2.2% | 0.64 | 1.16 | TP1 + TP2, +0.80R, +$1.79 |
| USELESS | 19 Nov 10:51 → 21:35 | 61 | 4h / −3.2% | 0.75 | 1.18 | TP1 + TP2, +0.96R, +$1.58 |
| BLUR | 20 Nov 19:05 → 21 Nov 03:35 | 60 | 1h / −3.0% | 0.96 | 1.65 | TP1 + TP2, +1.06R, +$2.77 |
| ETHFI | 22 Nov 02:40 → 13:55 | 60 | 2h / −2.2% | 0.77 | 0.27 | **Stop, −1.15R, −$4.34** |
| STBL | 22 Nov 13:50 → 23 Nov 13:25 | 61 | 4h / −2.2% | 0.57 | 0.71 | TP1 + break-even, +0.22R, +$0.48 |
| JTO | 22 Nov 18:25 → 23 Nov 14:01 | 56 | 7h / −4.1% | 0.39 | 0.26 | **Stop, −1.03R, −$5.36** |
| NEAR | 22 Nov 18:31 → 23 Nov 14:01 | 56 | 5h / −1.9% | 1.02 | 0.49 | **Stop, −1.16R, −$3.33** |

- **Winners:**
  - Every live winner reached TP1 within hours, while BTC was flat to falling. Six hours after the exit, all were
    3–10% below our entry, so the shorts were right and the targets left money on the table.
  - TP1 was often close (0.37–0.65R), so the wins were small in R.
- **MELANIA:** a deep drop (−8.1%) put the stop 10% away, so TP1 was only 0.43R. It drifted sideways for 24h and
  made only +0.19R. Deep drops give poor reward for the risk.
- **ETHFI (22 Nov), stop:** entered at 02:40. BTC then ran from 58.9k to 61.6k between 06:00 and 12:00, and ETHFI was
  stopped at 13:55. It was the second ETHFI short in three days; the first won.
- **STBL:** TP1 filled. Then BTC's 23 Nov spike pushed it 3R against us, and the break-even stop closed the rest at no
  loss. STBL then ran +17%. **The break-even stop earned its keep.**
- **JTO and NEAR, stops:** both were opened on 22 Nov evening and both stopped at 14:01 on 23 Nov, when BTC jumped
  4.8% in two hours. These two losses are one event, not two separate bad calls.
  - NEAR ($96M OI) is a large coin that moves with BTC.
  - JTO had little volume ($11k/h). Six hours later both were back near entry (JTO +2.7%, NEAR −0.6%).
- **SOPH (paper):** shorted under an hour after a fresh spike, 6.8% below it, with funding strongly positive. It went
  0.87R against us, then came back to a flat 24h exit.

## Paper week on the 2% rule (16–17 Nov): 3 closed, +1.37R, +$6.50
Live trading was off (Paul's call after the CASHCAT loss), so all three were paper trades on the 2% rule. RUNE
(score 61, entry 0.55536, opened 17 Nov 15:31) was still open when live trading restarted on 17 Nov at 23:35. It stays
a paper trade to the end.

- **ICP: winner, +1.75R (+$7.16), 24h time exit after TP1.**
  - **Entry** 16 Nov 23:01 at 2.49, score 61, +11.5% in 24h. The peak (2.5686) was 1h old and price was 3.1% below it.
  - **What happened:** TP1 (2.267) filled. The rest was still in profit after 24h (low 2.216) and closed on the time limit.
  - **Lesson:** a fresh peak with a 3%+ drop works, the opposite of MEGA (fresh peak, 1.6% drop). It fits the
    15 Nov finding that a 2% drop matters most when the peak is fresh.
- **PURR: winner, +0.62R (+$1.28), TP1 + TP2.**
  - **Entry** 17 Nov 01:01 at 0.093603, score 56, +6.1% in 24h. The peak was 3h old and price was 2.3% below it.
  - **Funding was strongly positive** (+0.04%/h), so longs were paying shorts.
  - **What happened:** TP1 and TP2 filled by 09:20. Only a small win in R, because TP1 was close.
- **HMSTR: loser, −1.0R (−$1.94), stop.**
  - **Entry** 17 Nov 02:05 at 0.000143, score 63, only +5.2% in 24h. The peak was 3h old and price was 2.1% below it,
    just over the 2% line.
  - **What happened:** it barely went our way (low 0.000142, about 0.2R), then pushed back above the peak and took the
    stop at 12:15.
  - **Points to note:**
    - HMSTR's price moves in steps of 0.000001, which is 0.7% of the price. A "2% drop" is only three price steps,
      so the signal is coarse.
    - Its 24h move (+5.2%) was the smallest of the three.
- **Takeaway:** a small sample, but it points the same way as the backtest. Drops of 3%+ worked; a drop only just
  over 2% on a weak pump lost.

## Losing trades

**Decision (16 Nov, Paul):** after the two losses below, the drop rule goes back to **2%** (stop still at least 2% above
the peak). Trading is **paper only for the week** to 21 Nov. Paul's manual AMD long stays untouched: in paper mode the
bot doesn't even connect to Hyperliquid. At the 21 Nov review, judge the 2% rule on that week's paper trades
before going live again.

### CASHCAT — 16 Nov, live, −$8.38 (−1.01R): the last live trade before the paper week
- **Entry** 05:05 UTC at 0.044428, score 58, +7.5% in 24h. The peak (0.047519, 03:00 candle) was 2h old and price was
  **6.5% below it**, so it would have passed even the old 3% rule. **The drop rule wasn't the problem here.**
- **Stop** 0.048487 (2% above the peak), 9.1% away from entry. TP1 0.041649 was 0.68R away. (The 0.75R TP1 floor is
  applied before the stop is widened to the peak, as in the backtest, so the final ratio can fall below 0.75R.)
- **Other readings:** funding was **negative** (−0.009%/h, so shorts were paying), not far from the −0.02% limit.
  OI was $7.4M and falling (−2.4% in 1h).
- **What happened:** at best the trade was 0.26R in profit (low 0.04338 at 06:00). Then a **second pump wave** came:
  0.0466 at 08:00, then 0.0511 at 09:00 on $527k volume (about 4× the hours before). The stop hit at 09:35. CASHCAT
  went on to 0.0532 at 10:00 on $1M volume. The stop was right to get us out.
- **Why it lost:** the same story as SOPH on 13 Nov. A deep pullback in a coin that's still attracting volume isn't a
  top, and a second wave came within hours. It was the biggest loss in dollars so far ($8.38) because the risk was
  10% of a pot of about $83.
- **Checked, but no rule from it:** in the 2% backtest, neither wide stops (8%+ away: +3.9R) nor deep drops (5–8%:
  +1.3R) clearly lose. So this is a loss the rules accept, not a gap in them.
- **Watch at the review:** negative funding at entry (shorts paying), and volume picking up again in the hours after
  entry.

### 15 Nov: two live losses on the first day of the 1% rule (MEGA −$4.10, VVV −$3.77, −2.1R in all)
Both were live trades and both were stopped. **Neither would have been taken under the 3% rule**, so these are the
first real cost of the 14 Nov change. A losing run like this is what the backtest warned about (−18.9R worst run), and
two trades don't prove the rule wrong.

**MEGA, −$4.10 (−1.08R):**
- **Entry** 08:01 UTC at 0.048583, score 56, +8.5% in 24h. **The peak (0.049361, 07:00 candle) was only 1h old**, and
  price was only **1.6% off it**. Funding +0.00125%, OI $7.9M, flat (+0.3% in 1h).
- **What happened:** MEGA had made a higher high in every hour from 02:00 to 07:00. At best the trade was 0.33R in
  profit (low 0.04792); TP1 needed 0.98R. The 09:00 candle broke out to 0.05082 on the highest volume of the day
  ($312k against about $180k) and took the stop at 09:40, filled at 0.05069 (a little slippage past 0.05058).
- **After:** it topped at 0.0513 at 13:00, then drifted back to about 0.0499. That's still above our entry, so even
  holding on wouldn't have paid.
- **Lesson:** this is the USUAL/BIO pattern again: a fresh peak, a shallow dip and a trend still making higher highs.
  The backtest shows this group is the weak spot of the 1% rule (see recommendation below).

**VVV, −$3.77 (−1.02R):**
- **Entry** 13:01 UTC at 19.785, score 56, +10.0% in 24h. The peak (20.272) was 9h old and price was 2.4% below it,
  so it was a reasonable-looking setup. OI was large ($51M) and flat; funding +0.00125%.
- **What happened:** the trade moved the right way at first. The low was 19.253 at 15:00, 0.60R in profit; TP1 needed
  1.30R. Then VVV ground up all afternoon and evening with no single spike, broke the peak at about 16:00, and took
  the stop (20.674) at 23:05, filled at 20.677. It was in the trade 10 hours.
- **One warning sign:** at 09:00, 4h before entry, VVV had already gone back to 20.21, within 0.3% of the peak, on
  heavy volume ($1.26M). Buyers were still defending the highs.
- **Lesson:** a normal loss. The setup was fine on paper, but TP1 at 1.30R was a long way off for a $51M coin moving
  2–3% a day. Large, slow coins need a long time to reach TP1, which gives the trend time to resume.

**Recommendation (Paul to decide):** add one rule. **If the peak is under 2h old, require a 2% drop. Otherwise 1% is
enough.** In the 1% backtest (153 trades, 17 Jul–14 Nov):
| Group | Trades | Total R | 1st / 2nd half | Stopped |
|---|---|---|---|---|
| Peak under 2h old and drop under 2% (MEGA's type) | 40 | **−4.9R** | −2.9 / −2.0 | 48% |
| Everything else | 113 | **+20.9R** | +20.2 / +0.8 | 30% |
| All (the current rule) | 153 | +16.0R | +17.2 / −1.3 | 33% |

- **What the new rule changes:**
  - It cuts the one group that lost in both halves, which lifts total R and makes the 2nd half positive.
  - The worst run improves from −18.9R to −12.5R.
  - It keeps about three quarters of the trades.
  - It would have skipped MEGA. VVV would still have been taken.
- **Caveat:** these numbers come from re-slicing the existing trade list, not a full rerun. A full rerun would
  account for slots freed by skipped trades. Run it before switching.
- **Watch, but don't add a rule yet:** a retest of the peak (within 0.5%) in the 4 hours before entry, as VVV showed.
  The older "no retest in 3h" test was flat (+0.2R), so there isn't enough evidence for it.

### USUAL — 9 Nov, live, −$1.60 (−1.07R)
- **Entry** 15:05 UTC at 0.01062, score 63, +6.2% in 24h. It was the last live trade before Paul paused live
  trading at 15:37.
- **Stop** 0.01088. The peak was 0.01083 (14:00 candle), so price was only **1.9% off the peak** and the stop sat
  just **0.46% above it**.
- **What happened:** the 15:00 candle ran on to 0.01097 on heavy volume (about 100k against 5–10k overnight) and
  took the stop at 15:35, filled at 0.01089. At 17:00 it was 0.01076, still above our entry: no reversal yet.
- **Why it lost:** the same pattern as W, MET and BIO. The pump was still running, and the stop sat just above
  the high. **The 9 Nov rule would have skipped it** (it was 1.9% off the peak, under the new 3% minimum).

### BIO — 9 Nov, live, −$1.65 (−1.15R)
- **Entry** 13:10 UTC at 0.020278, score 55 (just at the bar), +5.0% in 24h, bounce risk LOW, BTC below 4h EMA.
  Reasons: RSI 80.8, StochRSI bearish cross at 95/98, price at the upper Bollinger band, a red candle after 3 green.
- **Stop** 0.020745 (+2.3%, 1.5× ATR). The peak was 0.020529 at 11:00, so the stop sat only **1.05% above it**.
- **What happened:** price never went our way. The 13:00 candle pushed through the 11:00 high to 0.020829. The
  stop triggered at 13:51 and filled at about 0.020797, 0.25% worse than the trigger.
- **Why it lost:**
  1. **Not rolled over, again.** It was only 1.1% off a peak 2h old, the minimum our rule allows. The 11:00
     candle was a heavy-volume wick (about 53k against 2–5k normal) and 12:00 made a lower high, but price was
     still holding near the top, not falling.
  2. **The "+5%" was a recovery, not a pump.** BIO flushed −5% at 21:00 on 8 Nov (about 40k volume) and spent
     the morning climbing back. Shorting the top of a V-shaped recovery is weaker than shorting an exhausted pump.
  3. **The score was a one-scan spike.** 48 before entry, 55 at entry, 48 five minutes later, then 38.
  4. **The stop was just above an obvious high,** as with MET.
- **After the stop** (checked at 16:30): BIO peaked at **0.02093 at 13:55**, 0.89% above our stop and 3.2% above
  entry. It pushed again to 0.020865 at 15:15, then turned and fell to 0.020179 by 16:25, 0.5% below entry.
  TP1 (0.019796) hadn't been reached. A stop 2% above the 11:00 peak (0.020940) would have survived by just
  0.00001, but it would have needed a 3.3% stop. At the same $1.43 risk, that means a position about 30% smaller.
- **The backtest tweaks would have skipped it:** a 1.1% drop from the peak fails the "drop ≥3%" filter, and the
  stop was less than 2% above the peak.

### MERL — 8 Nov, live, −$0.09 (−0.07R): right call, nothing earned
- **Entry** 21:40 UTC at 0.031311, score 65, +5.4% in 24h, 4.6% off a peak 1h earlier. Stop 0.032301 (+3.2%).
- **TP1 was 0.031283, only 0.09% below entry** (Fib 23.6%), smaller than the 0.09% round-trip fees. A
  normal wiggle filled half the position within seconds, for about $0.02.
- **The break-even stop fired at once.** The 21:45 scan moved the stop to 0.03128 (0.1% below entry), but price
  had bounced to about 0.0314, *above* that level. A buy-stop below the market triggers immediately, so the other
  half closed at about 0.0314, a small loss after fees.
- **Then MERL did what we expected:** it fell to 0.03004 by 21:55, 4% below entry. TP2 (0.030917) would have
  filled within 10 minutes, for about +$0.24. The short was right; the exits threw it away.
- **Two faults to fix:**
  1. **TP1 can sit almost on top of entry.** Nothing sets a minimum distance. The backtest found the same
     problem: TP1 averages only about 0.6R.
  2. **The break-even stop can be placed below the market** when price has bounced after TP1. It then fires
     straight away. This is an execution bug rather than a strategy choice. The backtest models the same effect.
- **Fixed on 8 Nov** (at Paul's request, ahead of the review): TP1 must now be at least 0.75R below entry,
  and the break-even stop only goes in once price is 0.3% below it. With the new rule MERL's TP1 would have
  been 0.030291 (−3.3%), which it reached. In the 120-day backtest the change moved the total from −12.9R to
  **+5.4R** (first half +15.7R, second half −10.3R). It wins less often (50% against 61%), but wins are bigger.
  The worst losing run is still −25.2R.

### MET — 7 Nov, live, −$1.21 (−1.09R)
- **Entry** 11:10 UTC at 0.29372, score 63, +6.3% in 24h, bounce risk LOW. BTC below its 4h EMA.
- **Stop** 0.30156 (+2.7%, 1.5× ATR). The morning high was 0.30028, so the stop sat only **0.4% above it**.
- **What happened:** the best price in our favour was 0.29123 at 11:15, only 0.85% down. A heavy-volume candle
  (about 3× normal) bought that dip, and price climbed back to 0.298 by 11:30. A 13:00 wick to 0.304 took the
  stop, which filled at 0.30204, 0.16% worse than the trigger. MET was at 0.2969 at 13:20, still above our entry.
- **Why it lost:**
  1. **The pump hadn't finished.** The coin was 2.2% off its peak and had been holding a tight range for 3 hours.
     That passes our "rolled over" rule (1% below the peak, peak 1h+ ago), but it was sideways, not falling.
  2. **The stop sat just above an obvious high.** Retests and wicks through a fresh high are common, and the
     margin above it was only 0.4%.
  3. **The score jumped around.** MET scored about 50 earlier, 63 at entry and 43 at the exit. The 63 was one
     5-minute snapshot.
- **What went right:** the 25% margin cap held risk to 2% of the pot (not 10%), so the loss was small. The stop
  was on the exchange and filled with little slippage.

### W — 6 Nov, paper (before live), −$1.36 (−1.0R)
- **Entry** 14:20 UTC at 0.01137, score 65, +5.9% in 24h. It was stopped at 0.01160 within 20 minutes.
- **Why it lost:** the pump was still going. W reached +13.4% in 24h by 17:10, when the next W trade (live)
  went in higher and won at TP1 (+$1.03). The same pattern as MET: we shorted before the move was done.

(The live W safety-net close on 6 Nov, −$0.17, was an order-format bug, fixed the same day. It wasn't a
strategy loss.)

## Winning trades
Winners get a note too, so the review can see what a good setup looks like, not only what a bad one does.

### BOME, AVAX, MET — 9 Nov, paper (live paused), +1.33R / +1.11R / +1.27R
- **Entries** 16:05–16:15 UTC, scores 60 / 75 / 58, +6.1% / +9.0% / +10.8% in 24h. These were under the 8 Nov
  rules (TP1 at least 0.75R away), just before the 3% rule went in at 16:37.
- **All three reached TP2.** BOME and AVAX got there within 3 hours, and MET overnight. Starting stops were 2.4% /
  2.9% / 3.7% above entry.
- **What went right:** TP1 was far enough from entry to be worth having, and after TP1 the break-even stop sat
  below entry, so the second half ran to TP2. This is the pattern the 8 Nov exit fix was meant to produce. Before it
  (USUAL, W, ZEC on 6 Nov) winners closed at TP1 alone for only +0.3R to +0.6R.

### Earlier winners — 6 Nov
USUAL (paper, +0.30R), W (live, +0.58R) and ZEC (live, +0.34R) all hit TP1. W went in when the coin was +13.4%
on the day, after the paper W short at +5.9% had been stopped. The later entry, once the pump was further along,
won.

## Orders the exchange blocked

### SOPH — 10 Nov, live order rejected, logged as paper
- **Signal** 14:15 UTC at 0.001443, score 60, +16.8% in 24h. Stop 0.001531, TP1 0.001372, TP2 0.0013325.
- **Hyperliquid rejected the order:** "Cannot increase position when open interest is at cap." SOPH had hit the
  exchange's limit on open positions, so nobody could add to one. The bot logged a paper trade instead.
- **What happened next:** it dropped to 0.001387 (1.1% short of TP1), bounced to 0.00149, then fell to 0.00138 by
  about 17:30. Funding was −0.018%/h, just inside our −0.02% limit, so the coin was crowded with shorts.
- **Lessons:**
  1. An open-interest cap is an exchange limit, not a strategy fault. It tends to hit the most crowded coins,
     which are also the ones with the most squeeze risk.
  2. Paul asked whether to enter late, at 0.00138. By the rules it was too late: the score was down to 26 and the
     original stop was 10.9% away, against about 3.4% left to TP2.
- **For the review:** count how often the cap blocks an entry, and whether funding close to the limit goes with
  bigger moves against us. From the evening of 10 Nov the bot records funding, open interest (USD) and its 1h change
  on every trade and blocked setup, plus `order_error` when the exchange rejects an order. Log only.

## Rule change on 9 Nov (brought forward at Paul's request)
Four of five losers (W, MET, BIO, USUAL) were shorted while the pump was still running, with the stop just above the
peak. From 9 Nov the bot needs **price at least 3% below the peak** (was 1%) and puts the **stop at least 2% above
the peak** (on top of 1.5× ATR, still capped at 10%). Over 120 days this scored **70 trades, 64% won, +6.2R, worst
run −6.0R** (against 157 trades, +5.4R, worst run −25.2R before). It trades about half as often, and the second
half was flat (−0.2R), so it isn't proven. Judge it at the 14 Nov review. Live trading was paused at the time (Paul's
manual AMD long), so the first trades under it come once live is switched back on.

## Blocked-setup log (from 9 Nov evening, log only)
To judge the 3% rule, the bot now records every setup that scored 55+ and was stopped only by the rolled-over
rule. It places no order, sends no alert, and doesn't touch the pot or limits. Each one is followed like a paper
trade, twice: with the stop the old rules would have used (`r`) and with the new rule's wider stop (`r_new_stop`).
`old_rule_ok` is true when the rules before 9 Nov would have traded it. They sit in `state/state.json` under
`blocked_open` and `blocked_closed`, with a one-line summary in the daily tally. If the `old_rule_ok` ones add up
to a loss, the rule saved money; if they add up to a gain, it cost money.

The near-miss log now keeps each coin's **highest** score of the day (it used to keep the first).

## Break-even stop after TP1 (study, 10 Nov)
Paul asked how many trades that hit TP1 go on to TP2, and how many get stopped at break-even. Backtest, current
rules, 120 days: 43 of 70 trades hit TP1.
| After TP1 | Trades | Share | Average R |
|---|---|---|---|
| Reached TP2 | 21 | 49% | +0.88 |
| Stopped at break-even | 14 | 33% | +0.35 |
| Closed at 24h | 8 | 19% | +0.91 |

What the 14 break-even stops did next: only **3** went on to TP2 before the original stop, **5** went on up to the
original stop (break-even saved about 1R on each), and 6 did neither within 24h. Other stop levels after TP1, total R:
break-even +6.2R, stop at entry +0.25R +5.1R, stop halfway (+0.5R) +7.0R, original stop kept +6.7R. Those gaps are
within noise, and on the 8–9 Nov rules break-even came out best (+5.4R). **Verdict: keep break-even.** It doesn't cost
much, and it stops a TP1 winner turning into a loss. Real trades so far: ZEC and MERL closed at break-even (MERL from
the bug fixed 8 Nov); the 9 Nov paper trades BOME, AVAX and MET all reached TP2. Recheck with real trades at the review.

## Patterns to check at the review
- **(21 Nov) Fresh-peak filter:** decide whether to require a 2% drop when the peak is under 2h old (see 15 Nov
  losses). Do a full backtest rerun first.
- **(21 Nov) Second-wave pumps (SOPH 13 Nov, CASHCAT 16 Nov):** do losers have negative funding at entry, or volume
  rising again within 2h? Could a volume check in the hours after entry close those trades early?
- **(21 Nov) Slow, large coins:** do trades with TP1 over 1.2R or OI over $30M stop more often? (VVV, 15 Nov.)
- Losers (W, MET, BIO, USUAL) were all shorted **while the coin was still pushing up**. Do winners show a deeper drop from the peak,
  or a clear lower high, before entry?
- **Stop distance above the recent high:** compare winners and losers. Is 0.4% too tight?
- **Score at entry versus the score on the scans before and after:** do one-off spikes lose more often?
- **Near-misses (score 50–54):** how would they have done? That tells us whether 55 is the right bar.
- Win rate, average win against average loss (in R), and how often TP1, TP2, the break-even stop and the 24h
  close each happen.

## Running tally
| Date | Coin | Mode | Score | Result | R | P&L |
|---|---|---|---|---|---|---|
| 6 Nov | USUAL | paper | 55 | TP1 | +0.30 | +$0.28 |
| 6 Nov | W | paper | 65 | Stop | −1.00 | −$1.36 |
| 6 Nov | W | live | 55 | TP1 | +0.58 | +$1.03 |
| 6 Nov | ZEC | live | 58 | TP1 + break-even | +0.34 | +$0.86 |
| 7 Nov | MET | live | 63 | Stop | −1.09 | −$1.21 |
| 8 Nov | MERL | live | 65 | TP1 + break-even | −0.07 | −$0.09 |
| 9 Nov | BIO | live | 55 | Stop | −1.15 | −$1.65 |
| 9 Nov | USUAL | live | 63 | Stop | −1.07 | −$1.60 |
| 9 Nov | BOME | paper | 60 | TP1 + TP2 | +1.33 | +$1.38 |
| 9 Nov | AVAX | paper | 75 | TP1 + TP2 | +1.11 | +$2.32 |
| 9 Nov | MET | paper | 58 | TP1 + TP2 | +1.27 | +$2.03 |
| 10 Nov | SOPH | paper (order rejected, OI cap) | 60 | TP1 + TP2 | +1.03 | +$3.04 |
| 13 Nov | SOPH | paper (live paused) | 55 | Stop | −1.00 | −$3.05 |
| 15 Nov | MEGA | live | 56 | Stop | −1.08 | −$4.10 |
| 15 Nov | VVV | live | 56 | Stop | −1.02 | −$3.77 |
| 16 Nov | CASHCAT | live | 58 | Stop | −1.01 | −$8.38 |
| 16 Nov | ICP | paper (2% rule) | 61 | TP1 + 24h exit | +1.75 | +$7.16 |
| 17 Nov | PURR | paper (2% rule) | 56 | TP1 + TP2 | +0.62 | +$1.28 |
| 17 Nov | HMSTR | paper (2% rule) | 63 | Stop | −1.00 | −$1.94 |
| 18 Nov | RUNE | paper | 61 | TP1 + TP2 | +0.71 | +$2.24 |
| 19 Nov | MELANIA | live | 56 | 24h exit | +0.19 | +$0.57 |
| 19 Nov | SOPH | paper | 60 | 24h exit | −0.04 | −$0.08 |
| 19 Nov | STRK | live | 58 | TP1 + TP2 | +0.61 | +$1.42 |
| 19 Nov | 2Z | live | 56 | TP1 + 24h exit | +0.89 | +$1.27 |
| 19 Nov | SYRUP | live | 55 | TP1 + TP2 | +0.45 | +$0.94 |
| 19 Nov | ETHFI | live | 63 | TP1 + TP2 | +0.80 | +$1.79 |
| 19 Nov | USELESS | live | 61 | TP1 + TP2 | +0.96 | +$1.58 |
| 21 Nov | BLUR | live | 60 | TP1 + TP2 | +1.06 | +$2.77 |
| 22 Nov | ETHFI | live | 60 | Stop | −1.15 | −$4.34 |
| 23 Nov | STBL | live | 61 | TP1 + break-even | +0.22 | +$0.48 |
| 23 Nov | JTO | live | 56 | Stop | −1.03 | −$5.36 |
| 23 Nov | NEAR | live | 56 | Stop | −1.16 | −$3.33 |
| 25 Nov | USUAL | live | 55 | TP1 + TP2 | +1.06 | +$1.13 |
| 26 Nov | GOAT | live | 60 | TP1 + 24h exit | +0.34 | +$0.69 |
| 26 Nov | BLUR | live | 55 | TP1 + TP2 | +1.37 | +$2.09 |
| 26 Nov | XPL | live | 60 | 24h exit | −0.20 | −$0.34 |
| 27 Nov | XTEN | live | 58 | Stop | −1.09 | −$2.44 |
| 28 Nov | MELANIA | live | 60 | TP1 + TP2 | +1.07 | +$1.19 |
| 28 Nov | SKY | live | 58 | TP1 + TP2 | +0.98 | +$1.19 |
| 30 Nov | MNT | live | 56 | TP1 + 24h exit | +0.38 | +$0.66 |
| 30 Nov | CASHCAT | live | 58 | Stop | −1.04 | −$1.54 |
| 30 Nov | CASHCAT | live | 65 | Stop | −1.06 | −$1.42 |
| 30 Nov | FOGO | live | 65 | TP1 + break-even | +0.33 | +$0.64 |
| 30 Nov | USELESS | live | 61 | Stop | −1.06 | −$1.10 |
| 30 Nov | PONS | live | 55 | TP1 + break-even | +0.47 | +$0.63 |
| 1 Dec | MET | live | 65 | Stop | −1.04 | −$1.02 |
| 1 Dec | 2Z | live | 65 | TP1 + TP2 | +0.61 | +$1.10 |
| 2 Dec | PNUT | live | 55 | Stop | −1.10 | −$1.08 |
| 3 Dec | USELESS | live | 65 | TP1 + TP2 | +2.19 | +$2.47 |
| 3 Dec | ALGO | live | 55 | Stop | −1.07 | −$2.90 |
| 3 Dec | STRK | live | 58 | Stop | −1.08 | −$2.11 |
| 3 Dec | ZEC | live | 55 | Stop | −1.02 | −$2.36 |
| 4 Dec | INIT | live | 55 | Stop | −1.07 | −$1.01 |
| 4 Dec | ZK | live | 56 | TP1 (one TP) | +1.48 | +$1.75 |
| 5 Dec | ZEC | live | 63 | 24h exit | +0.42 | +$0.89 |
| 6 Dec | ZETA | live | 70 | Stop (mid-hour entry, not a backtest signal) | −1.01 | −$1.47 |
| 6 Dec | ZETA | live | 56 | Stop (not a backtest signal) | −1.03 | −$1.22 |
| 6 Dec | ALGO | live | 60 | Stop | −1.03 | −$2.35 |
| 7 Dec | ZETA | live | 58 | Stop | −1.05 | −$0.96 |
| 7 Dec | FARTCOIN | live | 61 | Stop (mid-hour entry, not a backtest signal) | −1.04 | −$1.13 |
| 7 Dec | LINEA | live | 56 | Stop | −1.07 | −$0.73 |
| 8 Dec | FOGO | live | 56 | 24h exit (not a backtest signal) | +0.21 | +$0.16 |
| 8 Dec | XMR | live | 56 | Stop (not a backtest signal) | −1.01 | −$0.88 |
| 9 Dec | PONS | live | 58 | 24h exit | +0.14 | +$0.10 |
| 9 Dec | ACE | live | 60 | 24h exit | −0.06 | −$0.07 |
| 9 Dec | RUNE | live | 58 | closed on exchange | +0.95 | +$1.02 |
| 11 Dec | SUSHI | live | 61 | 24h exit | +0.80 | +$0.60 |
| 16 Dec | LIT | live | 63 | 24h exit | −0.87 | −$1.11 |
| 18 Dec | PUMP | live | 56 | 24h exit | −0.41 | −$0.40 |
| 29 Dec | FOGO | live | 55 | stop | −1.04 | −$1.18 |
| 29 Dec | BANANA | live | 58 | stop | −1.29 | −$1.67 |
| 30 Dec | ZEC | live | 63 | stop | −1.07 | −$0.92 |

## Backtest (run 8 Nov 2026): 120 days, 177 coins

Full table: [backtest/results.md](../backtest/results.md). Every trade: `backtest/trades.csv`. Rerun with
`python backtest/backtest.py` (read-only; it places no orders).

**The live rules lost money over the 120 days:** 173 trades, 61% won, average −0.07R, total −12.9R after fees.
They made +12.7R from July to mid-September, then lost −25.6R from mid-September to November.

**Why:**
- A win is usually smaller than a loss. TP1 averages 2.2% from entry but the stop averages 3.8%, so TP1 is
  worth only about 0.6R. Stops average −1.03R, TP1 + break-even +0.21R, TP1 + TP2 +0.84R.
- Many stops come early: 32 of 67 hit within 2 hours. That's the MET pattern, shorting before the pump has finished.

**Tweaks tested** (total R; first half / second half):
| Change | Trades | Total R | Halves | Worst run | Note |
|---|---|---|---|---|---|
| Live rules | 173 | −12.9 | +12.7 / −25.6 | −28.9R | |
| Stop at least 2% above the peak | 168 | −3.6 | +11.6 / −15.3 | −21.9R | stops fall from 39% to 28% |
| Drop ≥ 3% from peak + stop 2% above peak | 76 | −2.3 | +0.7 / −3.0 | −5.5R | steadiest, 76% won |
| Skip if TP1 < 0.75R | 67 | +2.3 | +12.1 / −9.8 | −12.2R | only plus total, still lost in half 2 |
| Stop 2% above peak + TP1 ≥ 0.75R | 44 | +2.4 | +6.0 / −3.6 | −8.3R | |
| Score 60+ | 112 | −14.6 | +4.3 / −18.9 | −22.1R | worse: a higher score doesn't help |
| Score 50+ | 257 | −10.7 | +15.1 / −25.8 | −28.6R | about the same as 55 |

**What it means:** no version made money in both halves, so none is a proven fix. Every change that
helped did the same two things: **wait for a real drop (3%+) before shorting** and **put the stop
clear of the peak (2%+)**. Those cut losing streaks a lot (−28.9R down to −5.5R). The score threshold isn't
the problem.

**Limits:** hourly candles, not every 5 minutes; when stop and target are inside one candle the
stop counts first (only 3 trades affected); no funding history; only coins listed today.
