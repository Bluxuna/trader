"""Technical analysis engine. Pure pandas math, no LLM and no I/O."""
import pandas as pd

from trader.domain.models import TechSummary, TimeframeView, Trend


def ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    avg_gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    return 100 - 100 / (1 + avg_gain / avg_loss)


def macd_histogram(close: pd.Series) -> pd.Series:
    macd = ema(close, 12) - ema(close, 26)
    return macd - ema(macd, 9)


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    prev_close = df["close"].shift()
    true_range = pd.concat(
        [df["high"] - df["low"], (df["high"] - prev_close).abs(), (df["low"] - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    return true_range.ewm(alpha=1 / period, adjust=False).mean()


def classify_trend(close: float, ema50: float, ema200: float) -> Trend:
    if close > ema50 > ema200:
        return "UP"
    if close < ema50 < ema200:
        return "DOWN"
    return "SIDEWAYS"


def _round(x: float) -> float:
    return float(f"{x:.6g}")  # 6 significant digits works for both BTC and tiny coins


def analyze_timeframe(timeframe: str, df: pd.DataFrame) -> TimeframeView:
    close = df["close"]
    ema20, ema50, ema200 = ema(close, 20), ema(close, 50), ema(close, 200)
    volume_avg = df["volume"].tail(20).mean()
    return TimeframeView(
        timeframe=timeframe,
        trend=classify_trend(close.iloc[-1], ema50.iloc[-1], ema200.iloc[-1]),
        close=_round(close.iloc[-1]),
        rsi=round(float(rsi(close).iloc[-1]), 1),
        macd_hist=_round(macd_histogram(close).iloc[-1]),
        ema20=_round(ema20.iloc[-1]),
        ema50=_round(ema50.iloc[-1]),
        ema200=_round(ema200.iloc[-1]),
        atr=_round(atr(df).iloc[-1]),
        volume_ratio=round(float(df["volume"].iloc[-1] / volume_avg), 2) if volume_avg else 0.0,
    )


def swing_levels(df: pd.DataFrame, window: int = 5, lookback: int = 200) -> tuple[list[float], list[float]]:
    """Swing highs and lows: a candle that is the extreme of `window` candles on each side."""
    recent = df.tail(lookback)
    size = 2 * window + 1
    highs = recent["high"][recent["high"] == recent["high"].rolling(size, center=True).max()]
    lows = recent["low"][recent["low"] == recent["low"].rolling(size, center=True).min()]
    return list(highs), list(lows)


def nearest_levels(levels: list[float], price: float, above: bool, count: int = 3, tolerance: float = 0.005) -> list[float]:
    """The `count` closest levels above/below price, merging levels within `tolerance` of each other."""
    candidates = sorted((lv for lv in levels if (lv > price) == above), key=lambda lv: abs(lv - price))
    kept: list[float] = []
    for level in candidates:
        if all(abs(level - k) / k > tolerance for k in kept):
            kept.append(level)
        if len(kept) == count:
            break
    return [_round(lv) for lv in kept]


def build_summary(
    asset: str,
    candles: dict[str, pd.DataFrame],
    primary_timeframe: str,
    funding_rate: float | None,
    open_interest: float | None,
) -> TechSummary:
    primary = candles[primary_timeframe]
    price = float(primary["close"].iloc[-1])
    highs, lows = swing_levels(primary)
    return TechSummary(
        asset=asset,
        price=_round(price),
        timeframes=[analyze_timeframe(tf, df) for tf, df in candles.items()],
        support=nearest_levels(lows, price, above=False),
        resistance=nearest_levels(highs, price, above=True),
        funding_rate=funding_rate,
        open_interest=open_interest,
    )
