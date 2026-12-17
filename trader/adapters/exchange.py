"""Binance USDT-M futures market data via ccxt (public endpoints, no API key needed)."""
import logging

import ccxt
import pandas as pd

log = logging.getLogger(__name__)


class BinanceFutures:
    def __init__(self):
        self._ex = ccxt.binanceusdm({"enableRateLimit": True})

    @staticmethod
    def _symbol(asset: str) -> str:
        return f"{asset}:USDT"  # BTC/USDT -> BTC/USDT:USDT (ccxt perpetual naming)

    def validate(self, asset: str) -> None:
        self._ex.load_markets()
        if self._symbol(asset) not in self._ex.markets:
            raise ValueError(f"{asset} is not listed on Binance USDT-M futures.")

    def candles(self, asset: str, timeframe: str, limit: int = 300) -> pd.DataFrame:
        """Closed candles only: the last row from the exchange is still forming, so it is dropped."""
        rows = self._ex.fetch_ohlcv(self._symbol(asset), timeframe, limit=limit)
        df = pd.DataFrame(rows, columns=["timestamp", "open", "high", "low", "close", "volume"])
        return df.iloc[:-1].reset_index(drop=True)

    def funding_rate(self, asset: str) -> float | None:
        try:
            return float(self._ex.fetch_funding_rate(self._symbol(asset))["fundingRate"])
        except Exception as exc:  # derivatives data is optional context
            log.warning("%s funding rate unavailable: %s", asset, exc)
            return None

    def open_interest(self, asset: str) -> float | None:
        try:
            return float(self._ex.fetch_open_interest(self._symbol(asset))["openInterestAmount"])
        except Exception as exc:
            log.warning("%s open interest unavailable: %s", asset, exc)
            return None
