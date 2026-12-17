# Setup and Runbook

See the project README.md for commands.

- Install: venv + `pip install -r requirements.txt`
- Config: copy `.env.example` to `.env`, set GEMINI_API_KEY (or Azure vars and LLM_PROVIDER=azure)
- Run: `python -m trader BTC ETH` (loop at each 4H close) or add `--once`
- Tests: `python -m pytest`

## Troubleshooting
- A coin is skipped with "Stale candles": exchange had not published the closed candle yet; it retries at the next close.
- One news feed returns 429: ignored, other feeds still used.
- Binance unreachable (geo-block): exchange adapter is the only place to change.
