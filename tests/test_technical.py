import numpy as np
import pandas as pd

from trader.services.technical import build_summary, classify_trend, nearest_levels, rsi, swing_levels


def make_candles(closes):
    closes = np.asarray(closes, dtype=float)
    return pd.DataFrame(
        {"timestamp": range(len(closes)), "open": closes, "high": closes + 1, "low": closes - 1,
         "close": closes, "volume": np.full(len(closes), 100.0)}
    )


def test_rsi_all_gains_is_100():
    assert rsi(pd.Series(np.arange(1.0, 60.0))).iloc[-1] == 100


def test_classify_trend():
    assert classify_trend(110, 105, 100) == "UP"
    assert classify_trend(90, 95, 100) == "DOWN"
    assert classify_trend(100, 95, 105) == "SIDEWAYS"


def test_uptrend_summary():
    df = make_candles(np.linspace(100, 300, 300))
    summary = build_summary("BTC/USDT", {"4h": df}, "4h", funding_rate=0.0001, open_interest=5.0)
    view = summary.timeframes[0]
    assert view.trend == "UP"
    assert view.rsi > 90
    assert summary.funding_rate == 0.0001


def test_swing_levels_found():
    closes = [100] * 10 + [120] + [100] * 10 + [80] + [100] * 10
    highs, lows = swing_levels(make_candles(closes), window=5)
    assert 121 in highs and 79 in lows


def test_nearest_levels_filters_and_merges():
    levels = [90, 89.9, 80, 110, 120]
    assert nearest_levels(levels, 100, above=False, count=2) == [90, 80]
    assert nearest_levels(levels, 100, above=True, count=1) == [110]
