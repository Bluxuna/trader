"""Plain data models shared by all layers. No I/O here."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Action = Literal["BUY", "SELL", "HOLD"]
Sentiment = Literal["Bullish", "Bearish", "Neutral"]
Trend = Literal["UP", "DOWN", "SIDEWAYS"]
Position = Literal["NONE", "LONG", "SHORT"]

# What the trader can actually do from each position. HOLD is impossible without a position.
ALLOWED_ACTIONS: dict[str, tuple[str, ...]] = {
    "NONE": ("BUY", "SELL"),
    "LONG": ("HOLD", "SELL"),
    "SHORT": ("HOLD", "BUY"),
}


def normalize_asset(text: str) -> str:
    """'btc', 'BTC/USDT', 'btcusdt' -> 'BTC/USDT'. Only USDT pairs are supported."""
    t = text.strip().upper().replace("-", "/")
    if "/" not in t:
        t = f"{t[:-4]}/USDT" if t.endswith("USDT") and len(t) > 4 else f"{t}/USDT"
    base, quote = t.split("/", 1)
    if not base or quote != "USDT":
        raise ValueError(f"Unsupported asset '{text}'. Use a coin like BTC or ETH/USDT.")
    return f"{base}/USDT"


class NewsItem(BaseModel):
    title: str
    source: str
    summary: str = ""
    published: datetime | None = None


class TimeframeView(BaseModel):
    timeframe: str
    trend: Trend
    close: float
    rsi: float
    macd_hist: float
    ema20: float
    ema50: float
    ema200: float
    atr: float
    volume_ratio: float  # last candle volume / 20-candle average


class TechSummary(BaseModel):
    asset: str
    price: float
    timeframes: list[TimeframeView]
    support: list[float]
    resistance: list[float]
    funding_rate: float | None = None
    open_interest: float | None = None


class SentimentReport(BaseModel):
    sentiment: Sentiment = "Neutral"
    takeaways: list[str] = Field(default_factory=list)
    catalysts: list[str] = Field(default_factory=list)


class KeyLevels(BaseModel):
    support: float | None = None
    resistance: float | None = None


class Signal(BaseModel):
    asset: str
    timeframe: str
    signal: Action
    confidence: int = Field(ge=0, le=100)
    strategy: str = ""
    key_levels: KeyLevels = Field(default_factory=KeyLevels)
    reasoning: str = ""
    choppy: float | None = None  # probability (0-1) that the market has no clear edge


class AlertRecord(BaseModel):
    """A previously delivered alert, used for duplicate detection."""

    signal: Action
    created_at: datetime
