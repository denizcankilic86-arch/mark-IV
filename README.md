# Mark IV - the multi-agent prototype

Part of a hobby project: a Python bot that trades Binance USDT-M futures with virtual money on real market data. There is no real-order code and no real API keys are used.

First version that ran end to end: live Binance data in, virtual trades out.

## What I was trying to do in this version
- Trade 10 big USDT pairs at the same time (BTC, ETH, SOL, BNB, ADA, XRP, DOT, AVAX, LINK, DOGE) over websockets.
- Split the work into small "agents":
  - **Investor** produces a candidate signal from indicators (RSI, MACD, Bollinger, Stochastic RSI).
  - **Decision engine** only lets it through if several layers agree: price near support/resistance, indicator confluence, above-average volume, and order-book pressure.
  - **Inspector** judges every coin and every indicator separately, drops the ones that fail and mutates the parameters of the winners live.
- Memory modules (short-term and long-term) so the bot can "forget" old trades selectively.
- Risk controls: position size scaled to balance (5%, min $10, max $50), 5x leverage, stop distance kept inside a liquidation safety margin, commission + slippage model, trade skipped if the profit target can't cover costs, 60% cap on same-direction exposure, trailing stop.
- An "education lab" that replays Binance history until the bot reaches a 90% win rate.

## What I got wrong (and learned)
- **Chasing a 90% win rate.** Win rate ignores how big wins and losses are. A system can be profitable at 40% and lose money at 90%. I replaced this goal in Mark V.
- **Mutating parameters every second.** The Inspector kept changing settings from a handful of trades, which is mostly fitting noise. I added a minimum sample size and a cooldown between mutations, but the real fix came later (fixed parameters, offline optimization).
- **No honest backtest.** I could only watch the live paper bot for days. That is why Mark V is built around an offline backtest.

## Run
```bash
pip install pandas numpy aiohttp psutil
python core/engine.py
```
`TEST_MODE = True` in `config/settings.py` (virtual balance, real data).

> Disclaimer: educational project, not financial advice. Nothing here has traded real money.