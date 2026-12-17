from datetime import datetime, timedelta, timezone

from trader.domain.models import AlertRecord, Signal
from trader.services.gatekeeper import check

NOW = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)


def sig(action="BUY", confidence=80):
    return Signal(asset="BTC/USDT", timeframe="4h", signal=action, confidence=confidence, reasoning="x")


def test_blocks_hold():
    assert not check(sig("HOLD", 95), 75, None, NOW, 12).passed


def test_blocks_low_confidence():
    assert not check(sig(confidence=74), 75, None, NOW, 12).passed


def test_passes_good_signal():
    assert check(sig(), 75, None, NOW, 12).passed


def test_blocks_recent_duplicate_but_not_opposite_or_old():
    recent = AlertRecord(signal="BUY", created_at=NOW - timedelta(hours=4))
    old = AlertRecord(signal="BUY", created_at=NOW - timedelta(hours=13))
    assert not check(sig("BUY"), 75, recent, NOW, 12).passed
    assert check(sig("SELL"), 75, recent, NOW, 12).passed
    assert check(sig("BUY"), 75, old, NOW, 12).passed
