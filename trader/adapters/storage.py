"""SQLite log of every prediction (including HOLD and blocked ones)."""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from trader.domain.models import AlertRecord, SentimentReport, Signal

SCHEMA = """
CREATE TABLE IF NOT EXISTS predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    asset TEXT NOT NULL,
    timeframe TEXT NOT NULL,
    signal TEXT NOT NULL,
    confidence INTEGER NOT NULL,
    strategy TEXT,
    support REAL,
    resistance REAL,
    price REAL NOT NULL,
    sentiment TEXT,
    reasoning TEXT,
    alerted INTEGER NOT NULL,
    gate_reason TEXT
)
"""

USAGE_SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    label TEXT,
    model TEXT,
    input_tokens INTEGER NOT NULL,
    output_tokens INTEGER NOT NULL,
    thinking_tokens INTEGER NOT NULL,
    seconds REAL
)
"""


POSITION_SCHEMA = "CREATE TABLE IF NOT EXISTS positions (asset TEXT PRIMARY KEY, side TEXT NOT NULL)"


class Storage:
    def __init__(self, path: str):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.execute(SCHEMA)
        self._db.execute(USAGE_SCHEMA)
        self._db.execute(POSITION_SCHEMA)

    def save(self, signal: Signal, price: float, sentiment: SentimentReport, alerted: bool, gate_reason: str) -> None:
        self._db.execute(
            "INSERT INTO predictions (created_at, asset, timeframe, signal, confidence, strategy, support,"
            " resistance, price, sentiment, reasoning, alerted, gate_reason) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                datetime.now(timezone.utc).isoformat(),
                signal.asset,
                signal.timeframe,
                signal.signal,
                signal.confidence,
                signal.strategy,
                signal.key_levels.support,
                signal.key_levels.resistance,
                price,
                sentiment.sentiment,
                signal.reasoning,
                int(alerted),
                gate_reason,
            ),
        )
        self._db.commit()

    def last_alert(self, asset: str, timeframe: str) -> AlertRecord | None:
        row = self._db.execute(
            "SELECT signal, created_at FROM predictions WHERE asset=? AND timeframe=? AND alerted=1"
            " ORDER BY id DESC LIMIT 1",
            (asset, timeframe),
        ).fetchone()
        return AlertRecord(signal=row[0], created_at=datetime.fromisoformat(row[1])) if row else None

    def save_usage(self, u) -> None:
        self._db.execute(
            "INSERT INTO llm_usage (created_at, label, model, input_tokens, output_tokens, thinking_tokens, seconds)"
            " VALUES (?,?,?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), u.label, u.model, u.input_tokens,
             u.output_tokens, u.thinking_tokens, round(u.seconds, 2)),
        )
        self._db.commit()

    def usage_by_day(self) -> list[tuple]:
        return self._db.execute(
            "SELECT substr(created_at, 1, 10), COUNT(*), SUM(input_tokens), SUM(output_tokens), SUM(thinking_tokens)"
            " FROM llm_usage GROUP BY 1 ORDER BY 1"
        ).fetchall()

    def get_position(self, asset: str) -> str:
        row = self._db.execute("SELECT side FROM positions WHERE asset=?", (asset,)).fetchone()
        return row[0] if row else "NONE"

    def set_position(self, asset: str, side: str) -> None:
        self._db.execute("INSERT OR REPLACE INTO positions (asset, side) VALUES (?, ?)", (asset, side))
        self._db.commit()
