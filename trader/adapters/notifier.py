"""Alert delivery. Only the terminal for now; add a TelegramNotifier with the same send() later."""
from trader.domain.models import Signal


class ConsoleNotifier:
    def send(self, signal: Signal, price: float) -> None:
        lv = signal.key_levels
        print(
            f"\n{'=' * 60}\n"
            f"ALERT  {signal.signal}  {signal.asset}  [{signal.timeframe}]  confidence {signal.confidence}\n"
            f"Price: {price}   Support: {lv.support}   Resistance: {lv.resistance}\n"
            f"Strategy: {signal.strategy}\n"
            f"{signal.reasoning}\n"
            f"{'=' * 60}\n",
            flush=True,
        )
