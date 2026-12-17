# Trader

A crypto signal bot in Python. Type a coin and it answers **BUY**, **SELL** or **HOLD**. It never places trades: you decide and trade yourself.

> Not financial advice. Signals can be wrong. Use at your own risk.

## How it works

1. **Market data** (Binance USDT-M futures via ccxt): candles on 1h, 4h and 1d, funding rate, open interest.
2. **Technical engine** (plain pandas, no AI): RSI, MACD, EMAs, ATR, trend, support and resistance.
3. **News**: recent crypto and macro headlines from RSS feeds, classified Bullish, Bearish or Neutral.
4. **Analyst**: the Gemini Decisions API (`gemini-decision-2`) reads the numbers, the news and your strategies in `skills/`, and picks the action with a confidence score.
5. **Gatekeeper**: blocks HOLD alerts, low-confidence signals and duplicates.
6. **Log**: every prediction is saved in SQLite (`data/predictions.db`), along with token usage.

The answer depends on your position, because you cannot hold what you do not own:

| Your position | Possible answers |
|---|---|
| None | BUY or SELL |
| Long (you own it) | HOLD or SELL |
| Short (futures only) | HOLD or BUY |

## Setup

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env      # then put your GEMINI_API_KEY in .env
```

## Use it

Window:
```
.venv/bin/python -m trader.gui
```

Command line:
```
.venv/bin/python -m trader BTC ETH SOL                 # track coins, runs at every 4H candle close
.venv/bin/python -m trader BTC --once                  # one analysis now, then exit
.venv/bin/python -m trader --set-position BTC LONG     # tell the bot what you hold (NONE, LONG, SHORT)
.venv/bin/python -m trader --usage                     # token usage per day
.venv/bin/python -m pytest                             # tests
```

## Configuration (`.env`)

| Setting | Meaning |
|---|---|
| `ENGINE` | `decision` (default, fast and cheap) or `llm` (text model that writes reasoning) |
| `DECISION_MODEL` | Decisions API model, default `gemini-decision-2` |
| `GEMINI_API_KEY` | Google AI Studio key |
| `LLM_PROVIDER` | `gemini` or `azure`, used only when `ENGINE=llm` |
| `WATCHLIST` | default coins for the command line |
| `TIMEFRAME`, `CONFIDENCE_THRESHOLD`, `DUPLICATE_WINDOW_HOURS` | schedule and alert filters |

Never commit `.env`. It is git-ignored.

## Strategies

Every markdown file in `skills/` is one strategy. Edit them or add your own and the model uses them.

## Project layout

- `trader/domain/`: data models
- `trader/services/`: technical engine, analysts, gatekeeper
- `trader/adapters/`: exchange, news, Gemini and Azure clients, SQLite, notifier
- `trader/pipeline.py`: analysis of one coin and the scheduled run
- `trader/app.py`: wiring; `trader/__main__.py`: command line; `trader/gui.py`: window
- `prompts/`, `skills/`: agent instructions and strategies
- `knowledgebase/`: project notes and decisions
