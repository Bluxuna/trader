"""The pipeline: market data + news -> analyst -> gatekeeper -> log -> alert."""
import logging
import time
from dataclasses import dataclass
from datetime import datetime, timezone

import ccxt

from trader.config import Settings
from trader.domain.models import ALLOWED_ACTIONS, NewsItem, SentimentReport, Signal
from trader.services import gatekeeper
from trader.services.technical import build_summary

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Result:
    signal: Signal
    price: float
    sentiment: SentimentReport
    gate: gatekeeper.GateResult


class Pipeline:
    def __init__(self, settings: Settings, exchange, news, analyst, storage, notifier):
        self._s = settings
        self._exchange = exchange
        self._news = news
        self._analyst = analyst
        self._storage = storage
        self._notifier = notifier

    def analyze(self, asset: str, position: str | None = None, news: list[NewsItem] | None = None) -> Result:
        """Analyse one coin. `position` defaults to what is stored for the coin (NONE if unknown).
        The result is always logged; the gate result says whether it also deserves an alert."""
        s = self._s
        position = position or self._storage.get_position(asset)
        self._exchange.validate(asset)
        if news is None:
            news = self._fetch_news()

        candles = {tf: self._exchange.candles(asset, tf) for tf in s.timeframes}
        self._ensure_fresh(candles[s.timeframe], s.timeframe)
        summary = build_summary(
            asset, candles, s.timeframe, self._exchange.funding_rate(asset), self._exchange.open_interest(asset)
        )

        signal, sentiment = self._analyst.analyze(summary, news, position, s.timeframe)
        if signal.signal not in ALLOWED_ACTIONS[position]:
            raise ValueError(f"{signal.signal} is not possible with position {position}")

        gate = gatekeeper.check(
            signal,
            s.confidence_threshold,
            self._storage.last_alert(asset, s.timeframe),
            datetime.now(timezone.utc),
            s.duplicate_window_hours,
        )
        self._storage.save(signal, summary.price, sentiment, gate.passed, gate.reason)
        return Result(signal, summary.price, sentiment, gate)

    def run(self, assets: list[str]) -> None:
        """Scheduled run: analyse every coin and send an alert when the gatekeeper allows it."""
        news = self._fetch_news()
        for asset in assets:
            try:
                result = self.analyze(asset, news=news)
            except Exception:
                # Never guess: if anything fails, skip this coin for this run.
                log.exception("%s skipped this run", asset)
                continue
            if result.gate.passed:
                self._notifier.send(result.signal, result.price)
            else:
                log.info("%s %s (%d) not sent: %s", asset, result.signal.signal, result.signal.confidence, result.gate.reason)

    def _fetch_news(self) -> list[NewsItem]:
        try:
            return self._news.fetch()
        except Exception:
            log.exception("News fetch failed, continuing without news")
            return []

    @staticmethod
    def _ensure_fresh(df, timeframe: str) -> None:
        """The newest closed candle must be the one that just closed, otherwise data is stale."""
        period_ms = ccxt.Exchange.parse_timeframe(timeframe) * 1000
        expected = int(time.time() * 1000) // period_ms * period_ms - period_ms
        if int(df["timestamp"].iloc[-1]) != expected:
            raise RuntimeError(f"Stale {timeframe} candles (latest {df['timestamp'].iloc[-1]}, expected {expected})")
