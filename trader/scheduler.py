"""Timing helper: when does the next candle close?"""
import ccxt

CLOSE_DELAY_SECONDS = 15  # give the exchange a moment to publish the closed candle


def seconds_until_next_close(timeframe: str, now_ts: float) -> float:
    period = ccxt.Exchange.parse_timeframe(timeframe)
    next_close = (now_ts // period + 1) * period
    return next_close - now_ts + CLOSE_DELAY_SECONDS
