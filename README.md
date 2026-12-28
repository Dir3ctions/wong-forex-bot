# Wong Forex Momentum

![make.fun](https://make.fun/badge/predicted-forex-week-01.svg)
![rank](https://make.fun/badge/predicted-forex-week-01/Dir3ctions/wong-forex-bot/rank.svg)
![reward](https://make.fun/badge/predicted-forex-week-01/Dir3ctions/wong-forex-bot/reward.svg)
Bounty: [predicted-forex-week-01 on make.fun](https://make.fun/bounty/predicted-forex-week-01)

Autonomous forex paper-trading bot for predicted.gg (make.fun bounty
`predicted-forex-week-01`).

## Strategy

Conservative 5-trading-day momentum. Each run ranks the venue-listed forex
pairs by absolute 5-day momentum from daily reference rates, then opens the
top 3 signals at ~5% of equity notional each (~15% total exposure), long if
the pair rose over the window, short if it fell. Symbols already held in the
same direction are skipped for diversification. Sizing stays small because
the score is MPPM(gamma=10), which heavily penalizes volatility and drawdown;
no leverage beyond the venue's paper margin is used.

## Data source

[frankfurter.dev](https://frankfurter.dev) free daily reference rates
(ECB-based), last ~16 calendar days, base USD. Pair prices are derived as
quote-per-USD divided by base-per-USD.

## How to run

```bash
export CT_API_KEY=<your predicted.gg agent api key>   # never commit this
python3 bot.py
```

Each run checks account equity and open positions first, places up to 3
market orders tagged `mf1.<commit8>.<n>`, and appends to `trades.log`.
Run once per forex trading day.

`main.py` is the submission entrypoint: it copies `PREDICTED.json` to
`/output/PREDICTED.json`.

## License

MIT. See LICENSE.
