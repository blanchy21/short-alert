# Short Alert

Hourly moon-dump short alerts for Hyperliquid, sent to Telegram. Paper mode by default; live mode places real shorts with exchange-side stops (see "Paper / live switch").

- `moon_dump_monitor.py` — your scanner, unchanged. Its scoring is what decides the score.
- `short_alert.py` — runs the scan and adds the Short Seller rules:
  - score 55+, not in the Day 2 bounce zone
  - scored on **finished hourly candles only**, and new shorts open only in the first 10 minutes after the hour (since 9 Dec 2026: scoring the half-finished candle every 5 minutes caused mid-hour entries the backtest never takes)
  - rolled over = peak at least 60 real minutes ago (checked on 5m candles since 3 Dec 2026) and price at least 2% below it (3% on 9-14 Nov 2026, 1% on 14-16 Nov); stop at least 2% above the peak
    (setups scoring 55+ that this rule blocks are logged and followed on paper, for review: no orders, no alerts)
  - no new shorts while BTC is above a rising 4h EMA21
  - stop 1.5× ATR but at least 2% above the pump peak (max 10%), TP1 at the nearest strong support at least 1.5× the stop distance below entry, TP2 at least 2.5× (else exactly 1.5R / 2.5R; measured on the final stop since 1 Dec 2026)
  - one alert per coin per day, 24h max hold; half off at TP1, stop to break-even, rest at TP2
  - sizing and caps matched to Grokbot's Short Seller (see below)
- `state/state.json` — the paper-trade log (open, closed, near-misses). Committed back after each run.
  Each trade and blocked setup also records funding, open interest in USD (`oi_usd`) and its change over
  the last hour (`oi_chg_1h_pct`, from the bot's own snapshots in `oi_hist`). Log only, for the weekly review.
  A live order the exchange rejects (e.g. open interest at cap) is logged as paper with `order_error`.
- **Manual trades are ring-fenced.** Any position the bot didn't open (e.g. Paul's `xyz:AMD`) is never touched.
  The bot won't short that coin, it doesn't use the bot's open-short slot, and it's kept out of the pot:
  its unrealised P&L (gain or loss) and the margin it uses are both taken off, so the bot sizes only from money
  not tied up in it. The scan log lists them as "Ring-fenced manual positions".
- Daily tally to Telegram at 21:00 Dublin.

## Setup (about 10 minutes)

### 1. Telegram bot
1. In Telegram, message **@BotFather** → `/newbot` → pick a name. Copy the **token** it gives you.
2. Send any message (e.g. "hi") to your new bot.
3. Open `https://api.telegram.org/bot<TOKEN>/getUpdates` in a browser and copy the number after `"chat":{"id":` — that's your **chat ID**.

(If you still have the token and chat ID from the old Telegram setup, use those instead.)

### 2. GitHub repo
1. Create a new **private** repo on GitHub, e.g. `short-alert`.
2. Upload everything in this folder, including the hidden `.github` folder and `state/`.
   Easiest: `git init && git add . && git commit -m init && git remote add origin <repo-url> && git push -u origin main`
3. Repo → **Settings → Secrets and variables → Actions → New repository secret**:
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
4. Repo → **Actions** tab → enable workflows if asked → **short-alert → Run workflow** to test.
   The log shows every mooner scored and why it was or wasn't alerted.

After that it runs every 5 minutes (see step 4).

### 3. Turn off the Grokbot hourly runs
Once Telegram alerts are coming through, stop Short Seller's hourly paper runs on Grokbot so you're not paying for both.

### 4. Reliable hourly trigger (cron-job.org)
GitHub's own schedule is "best effort" and on this repo it skipped most hours, so it has been
removed: **cron-job.org is the only trigger.** If that job stops, nothing scans.
The repo is **public**, so Actions minutes are free and unlimited: it scans every **5 minutes**.
(If the repo is ever made private again, drop back to every 30 minutes — private repos get
2,000 free minutes a month, each run rounds up to 1 minute, and Actions stops when they run out.)
Public means anyone can read the code, `state/state.json` (trades and P&L) and run logs.
Secrets stay hidden and only you can run the workflow. Never commit keys or tokens.

1. **GitHub token:** github.com → Settings → Developer settings → Personal access tokens →
   **Fine-grained tokens** → Generate. Repository access: only `short-alert`. Permissions:
   **Actions: Read and write** (nothing else). Pick an expiry and set a reminder to renew it.
2. **cron-job.org:** sign up (free) → Create cronjob:
   - URL: `https://api.github.com/repos/blanchy21/short-alert/actions/workflows/short-alert.yml/dispatches`
   - Schedule: custom `2-59/5 * * * *` (every 5 minutes)
   - Advanced → Request method **POST**, headers:
     - `Accept: application/vnd.github+json`
     - `Authorization: Bearer <your token>`
     - `X-GitHub-Api-Version: 2022-11-28`
   - Request body: `{"ref":"main"}`
3. Save, then use **Test run**: it should return **204**, and a new run appears in the Actions tab.

## Paper / live switch

Repo → **Settings → Secrets and variables → Actions → Variables** tab:

| Variable | Values | Default |
|---|---|---|
| `TRADING_MODE` | `paper` or `live` | `paper` |
| `HL_NETWORK` | `testnet` or `mainnet` | `mainnet` |
| `HL_ACCOUNT_ADDRESS` | your main Hyperliquid wallet address (0x…) | — |

And one **secret**: `HL_API_PRIVATE_KEY` — the private key of a Hyperliquid **API wallet**
(app.hyperliquid.xyz → More → API → Generate). An API wallet can trade but cannot withdraw.

### Sizing and caps (same as Grokbot's Short Seller)
The **pot** is the live account value, with each open position's unrealised gain ignored and losses counted (on every Hyperliquid market, HIP-3 ones like xyz included)
(paper mode starts from `PAPER_START_POT` = $58), so trades grow only as the account grows.
- risk up to **10% of the pot** per trade (the loss if the stop hits)
- each short uses at most **25% of the pot as margin** — in practice this limits most trades to less than 10% risk
- up to **5× isolated**, stepped down so liquidation sits at least 1.5× the stop distance away
- at most **1 open short** (3 until 9 Dec 2026) (positions opened elsewhere on the account count too, including HIP-3 markets such as xyz:NVDA)
- all open shorts at their stops + today's realised losses ≤ **20% of the day-start pot**; trades are shrunk or skipped to fit
- **daily stop** at a 20% loss of the day-start pot — nothing new until the next Dublin day
- BTC and ETH excluded. No funding filter since 22 Dec 2026 (shorts used to be skipped below −0.02%/h; the backtest with real funding showed it cost about 4.7R over 130 days)

In live mode each alert:
1. opens a market short at that size
2. places a reduce-only **stop-loss** for the whole position straight away
   (if the stop is rejected, the position is closed immediately)
3. places two reduce-only take-profits: **half at TP1** (nearest strong support at least 1.5× the stop distance below entry) and
   **half at TP2** (first strong support at least 2.5× the stop distance below, else exactly 2.5R; max −20%).
   Trades too small to split (either half under $10) use one TP1 for the whole position.
4. once TP1 fills, the stop on the other half moves to **break-even** (0.1% below entry, covering fees),
   keeping TP2 in place. It moves only once price is at least 0.3% below that level; if price has bounced
   above it, the original stop stays until price drops back (otherwise the stop would fire at once)
5. closes whatever is left after 24h; real P&L (after fees) goes into the tally

Paper trades follow the same TP1 / break-even / TP2 path.

Trades under Hyperliquid's $10 minimum, or on a coin already held, are skipped. Setting `TRADING_MODE` back to `paper` stops new live trades;
live trades already open keep being managed until they close.

**Check the setup:** Actions → short-alert → Run workflow → tick the test box. It sends a Telegram
test and shows the Hyperliquid account value it can see. Places no orders.

**Go live in two steps:** first `HL_NETWORK=testnet` (use a testnet API wallet and testnet funds
from app.hyperliquid-testnet.xyz) with `TRADING_MODE=live`, watch a trade or two, then switch to `mainnet`.

## Changing the rules
All thresholds are at the top of `short_alert.py` (`MIN_SCORE`, `MAX_STOP_PCT`, `BTC_EMA_PERIOD`, etc.).
