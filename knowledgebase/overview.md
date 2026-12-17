# Overview

## Purpose
Human-in-the-Loop (HITL) crypto prediction bot. It does NOT execute trades. It ingests market and news data, analyzes it with deterministic code plus specialized AI agents, filters noise, and sends high-confidence signals to a human trader for manual execution.

## Design philosophy
- Code handles math and filtering (deterministic, no hallucination).
- AI handles context, synthesis and reasoning (news sentiment, multi-factor analysis).
- Strict noise/risk control: `HOLD` is a first-class signal to avoid overtrading in choppy markets.
- No LLM performs mathematical calculations.

## Goals
- Scheduled signals at candle close (e.g. 4H or 1D).
- Only high-confidence, well-reasoned signals reach the user.
- Log 100% of predictions to enable performance tracking and prompt/skill refinement.

## Non-goals
- Automatic order execution.

## Parameters (fill before implementation)
| Parameter | Value |
|---|---|
| Target assets | Chosen by user at run time (CLI args or WATCHLIST in .env), USDT pairs only |
| Primary timeframe | 4h (context: 1h and 1d) |
| Trading strategy / skills | Markdown files in `skills/`; the model picks the best fit or HOLD |
| Confidence threshold | 75 (CONFIDENCE_THRESHOLD in .env) |
| Notification channel | Terminal only for now; Telegram later via the same notifier interface |

## Status
- Stage: MVP built (2026-12-17). Needs a real LLM key for a live run.
- Next: add GEMINI_API_KEY, run live, then Telegram notifier and outcome tracking.
