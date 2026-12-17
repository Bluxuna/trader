# Decision Log

Newest first.

## 2026-12-17: Position-aware answers, Decisions API engine, GUI
- Signals depend on the trader's position: NONE -> BUY/SELL, LONG -> HOLD/SELL, SHORT -> HOLD/BUY. HOLD is impossible without a position.
- Default engine is Gemini Decisions API (gemini-decision-2): choice question for the action, yes/no for "choppy market", choice for news sentiment. Confidence = probability of the chosen option. ~0.4s per call, ~2k input tokens, 0 output.
- Text-LLM engine (Gemini/Azure) kept behind ENGINE=llm.
- Tkinter window (`python -m trader.gui`); worker thread posts results to a queue, never touches widgets.

## 2026-12-17: MVP implementation choices
- Python, plain REST for LLMs (Gemini default, Azure OpenAI supported) to avoid heavy SDKs.
- Binance USDT-M futures via ccxt for candles, funding rate, open interest (public, no key).
- Strategies live as markdown in `skills/`; one prediction call picks the best one or HOLD.
- Asset, timeframe and candle data always set by code, not by the model.
- Added `strategy` field to the signal JSON. Terminal alerts only; Telegram later.
- Any failure skips that coin for the run; no guessing.

## 2026-12-17: Adopt HITL multi-agent prediction design
- Decision: 5-layer pipeline; code for math/filtering, AI for news sentiment and synthesis; no auto-execution.
- Why: avoids LLM math errors and hallucinated numbers, keeps human control, reduces overtrading via HOLD + gatekeeper.

## 2026-12-17: Create knowledgebase
- Decision: Keep project knowledge as markdown in `knowledgebase/`.
