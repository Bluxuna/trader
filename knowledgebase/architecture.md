# Architecture

Scheduled 5-layer pipeline, triggered at candle close.

## Layers
1. **Data Ingestion (deterministic)**
   - Market stream: multi-timeframe OHLCV (1H, 4H, 1D), volume, Funding Rate, Open Interest via exchange APIs.
   - Information stream: crypto and macro news headlines/articles (news APIs or RSS).
2. **Parallel Processing (hybrid)**
   - Technical Analysis Engine (code): RSI, MACD, moving averages, multi-timeframe trend, support/resistance.
   - News & Sentiment Agent (AI): filters spam, finds high-impact catalysts (ETF, regulation, hacks, CPI/FED), outputs `Bullish | Bearish | Neutral` plus key facts.
3. **Core Prediction Agent (AI)**
   - Inputs: technical summary + sentiment report + custom trading skills/ruleset.
   - Output: strict JSON (see below).
4. **Gatekeeper (deterministic, veto power)**
   - Block `HOLD`.
   - Block `confidence < THRESHOLD`.
   - Block duplicates using recent alert history.
5. **Delivery and Feedback**
   - Alert delivery (e.g. Telegram) for passed signals only.
   - Database logs 100% of predictions: HOLDs, timestamps, price at generation, full reasoning.

## Data flow
Market Collector -> Technical Engine -> Core Agent
News Collector -> News & Sentiment Agent -> Core Agent
Core Agent -> Database (all signals) AND Gatekeeper -> User notification

## Core agent output schema
```json
{
  "asset": "BTC/USDT",
  "timeframe": "4H",
  "signal": "BUY | SELL | HOLD",
  "strategy": "skill name used",
  "confidence": 82,
  "key_levels": { "support": 94200, "resistance": 98500 },
  "reasoning": "Concise synthesis of technicals, derivatives data, and news sentiment."
}
```
Validate this schema in code; reject malformed output.

## Tech stack
Python 3.12, ccxt (Binance USDT-M futures), pandas, pydantic, httpx, feedparser, SQLite. LLM via plain REST: Gemini (default model gemini-4-hydrogen) or Azure OpenAI (LLM_PROVIDER in .env).

## Directory layout
`trader/domain` (models), `trader/services` (technical, sentiment, prediction, gatekeeper), `trader/adapters` (exchange, news, llm, storage, notifier), `trader/pipeline.py`, `prompts/`, `skills/`, `tests/`. See README.md.
