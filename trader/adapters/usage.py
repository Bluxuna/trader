"""Token usage tracking: logs every LLM call, saves it to SQLite, prints a per-run summary."""
import logging

from trader.adapters.llm import Usage
from trader.adapters.storage import Storage

log = logging.getLogger(__name__)


class UsageTracker:
    def __init__(self, storage: Storage):
        self._storage = storage
        self._run: list[Usage] = []

    def record(self, u: Usage) -> None:
        self._run.append(u)
        self._storage.save_usage(u)
        log.info(
            "LLM %s: in %s, out %s, thinking %s, total %s tokens, %.1fs",
            u.label, f"{u.input_tokens:,}", f"{u.output_tokens:,}", f"{u.thinking_tokens:,}",
            f"{u.total_tokens:,}", u.seconds,
        )

    def log_run_summary(self) -> None:
        if self._run:
            log.info(
                "Run usage: %d calls, in %s, out %s, thinking %s, total %s tokens",
                len(self._run),
                f"{sum(u.input_tokens for u in self._run):,}",
                f"{sum(u.output_tokens for u in self._run):,}",
                f"{sum(u.thinking_tokens for u in self._run):,}",
                f"{sum(u.total_tokens for u in self._run):,}",
            )
        self._run.clear()


def print_report(storage: Storage) -> None:
    """All-time and per-day totals from the database (python -m trader --usage)."""
    rows = storage.usage_by_day()
    if not rows:
        print("No LLM usage recorded yet.")
        return
    print(f"{'day':<12}{'calls':>7}{'input':>12}{'output':>10}{'thinking':>10}{'total':>12}")
    for day, calls, inp, out, think in rows:
        print(f"{day:<12}{calls:>7}{inp:>12,}{out:>10,}{think:>10,}{inp + out + think:>12,}")
    totals = [sum(r[i] for r in rows) for i in range(1, 5)]
    print(f"{'ALL':<12}{totals[0]:>7}{totals[1]:>12,}{totals[2]:>10,}{totals[3]:>10,}{sum(totals[1:]):>12,}")
