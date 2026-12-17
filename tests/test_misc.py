import pytest

from trader.adapters.llm import LLMError, _parse_json
from trader.adapters.storage import Storage
from trader.domain.models import SentimentReport, Signal, normalize_asset
from trader.scheduler import CLOSE_DELAY_SECONDS, seconds_until_next_close


def test_normalize_asset():
    assert normalize_asset("btc") == "BTC/USDT"
    assert normalize_asset("eth-usdt") == "ETH/USDT"
    assert normalize_asset("SOLUSDT") == "SOL/USDT"
    with pytest.raises(ValueError):
        normalize_asset("BTC/EUR")


def test_next_close_is_aligned_to_4h():
    # 01:00 UTC -> next 4h close at 04:00 -> 3h + delay
    assert seconds_until_next_close("4h", 3600) == 3 * 3600 + CLOSE_DELAY_SECONDS


def test_parse_json_handles_code_fences_and_rejects_garbage():
    assert _parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    with pytest.raises(LLMError):
        _parse_json("not json")


def test_storage_roundtrip_only_alerted_counts():
    db = Storage(":memory:")
    signal = Signal(asset="BTC/USDT", timeframe="4h", signal="BUY", confidence=80, reasoning="x")
    db.save(signal, 100.0, SentimentReport(), alerted=False, gate_reason="blocked")
    assert db.last_alert("BTC/USDT", "4h") is None
    db.save(signal, 100.0, SentimentReport(), alerted=True, gate_reason="passed")
    assert db.last_alert("BTC/USDT", "4h").signal == "BUY"


def test_usage_saved_and_summed():
    from trader.adapters.llm import Usage

    db = Storage(":memory:")
    db.save_usage(Usage("a", "m", 1000, 100, 50, 1.0))
    db.save_usage(Usage("b", "m", 500, 20, 0, 2.0))
    (day, calls, inp, out, think), = db.usage_by_day()
    assert (calls, inp, out, think) == (2, 1500, 120, 50)


def test_position_rules_and_storage():
    from trader.domain.models import ALLOWED_ACTIONS

    assert "HOLD" not in ALLOWED_ACTIONS["NONE"]
    db = Storage(":memory:")
    assert db.get_position("BTC/USDT") == "NONE"
    db.set_position("BTC/USDT", "LONG")
    assert db.get_position("BTC/USDT") == "LONG"
