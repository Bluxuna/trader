"""Deterministic filter between the prediction agent and the user. It can veto any signal."""
from dataclasses import dataclass
from datetime import datetime, timedelta

from trader.domain.models import AlertRecord, Signal


@dataclass(frozen=True)
class GateResult:
    passed: bool
    reason: str


def check(
    signal: Signal,
    threshold: int,
    last_alert: AlertRecord | None,
    now: datetime,
    duplicate_window_hours: int,
) -> GateResult:
    if signal.signal == "HOLD":
        return GateResult(False, "HOLD signal")
    if signal.confidence < threshold:
        return GateResult(False, f"confidence {signal.confidence} < {threshold}")
    if (
        last_alert
        and last_alert.signal == signal.signal
        and now - last_alert.created_at < timedelta(hours=duplicate_window_hours)
    ):
        return GateResult(False, f"duplicate {signal.signal} within {duplicate_window_hours}h")
    return GateResult(True, "passed")
