import pytest

from trader.domain.models import TechSummary
from trader.services.analyst import DecisionAnalyst

SUMMARY = TechSummary(asset="BTC/USDT", price=100.0, timeframes=[], support=[90.0], resistance=[110.0])


class FakeClient:
    def __init__(self, action, p):
        self.action, self.p = action, p
        self.calls = []

    def ask(self, text, questions, label=""):
        self.calls.append(questions)
        return {
            "action": {"choice": self.action, "probabilities": {self.action: self.p}},
            "choppy": {"noul": 0.7},
        }


def test_flat_trader_gets_buy_with_confidence_and_levels():
    client = FakeClient("BUY", 0.83)
    signal, sentiment = DecisionAnalyst(client).analyze(SUMMARY, [], "NONE", "4h")
    assert (signal.signal, signal.confidence, signal.choppy) == ("BUY", 83, 0.7)
    assert signal.key_levels.support == 90.0 and sentiment.sentiment == "Neutral"
    assert set(client.calls[0]["action"]["criteria"]) == {"BUY", "SELL"}  # no HOLD without a position


def test_impossible_action_is_rejected():
    with pytest.raises(ValueError):
        DecisionAnalyst(FakeClient("HOLD", 0.9)).analyze(SUMMARY, [], "NONE", "4h")
