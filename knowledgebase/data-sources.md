# Data Sources

| Source | Type | Used for | Notes |
|---|---|---|---|
| Exchange API (TODO, e.g. Binance/Bybit) | market | OHLCV 1H/4H/1D, volume, funding rate, open interest | Mind rate limits |
| News API / RSS (TODO) | news | crypto + macro headlines (ETF, regulation, hacks, CPI/FED) | Dedupe, filter spam |
| LLM provider (TODO) | AI | News agent, Core agent | Use structured output |
| Telegram Bot API (TODO) | delivery | alerts | |

## Credentials
Keys live in environment variables or a git-ignored `.env`. Never commit them.
Variable names: TODO.
