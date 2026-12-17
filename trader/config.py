"""Settings loaded from environment variables (.env)."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

DEFAULT_NEWS_FEEDS = (
    "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "https://cointelegraph.com/rss",
    "https://decrypt.co/feed",
    "https://www.cnbc.com/id/20910258/device/rss/rss.html",  # US economy / macro
)


@dataclass(frozen=True)
class Settings:
    engine: str
    decision_model: str
    llm_provider: str
    gemini_api_key: str
    gemini_model: str
    azure_endpoint: str
    azure_api_key: str
    azure_deployment: str
    azure_api_version: str
    watchlist: list[str]
    timeframe: str
    confidence_threshold: int
    duplicate_window_hours: int
    db_path: str
    news_feeds: tuple[str, ...] = DEFAULT_NEWS_FEEDS

    @property
    def timeframes(self) -> list[str]:
        """Timeframes analysed each run: 1h, the primary one, and 1d for trend."""
        return list(dict.fromkeys(["1h", self.timeframe, "1d"]))

    @classmethod
    def load(cls) -> "Settings":
        load_dotenv()
        env = os.environ.get
        return cls(
            engine=env("ENGINE", "decision").strip().lower(),
            decision_model=env("DECISION_MODEL", "gemini-decision-2").strip(),
            llm_provider=env("LLM_PROVIDER", "gemini").strip().lower(),
            gemini_api_key=env("GEMINI_API_KEY", "").strip(),
            gemini_model=env("GEMINI_MODEL", "gemini-4-hydrogen").strip(),
            azure_endpoint=env("AZURE_OPENAI_ENDPOINT", "").strip().rstrip("/"),
            azure_api_key=env("AZURE_OPENAI_API_KEY", "").strip(),
            azure_deployment=env("AZURE_OPENAI_DEPLOYMENT", "").strip(),
            azure_api_version=env("AZURE_OPENAI_API_VERSION", "2024-10-21").strip(),
            watchlist=[a for a in env("WATCHLIST", "").replace(" ", "").split(",") if a],
            timeframe=env("TIMEFRAME", "4h").strip(),
            confidence_threshold=int(env("CONFIDENCE_THRESHOLD", "75")),
            duplicate_window_hours=int(env("DUPLICATE_WINDOW_HOURS", "12")),
            db_path=env("DB_PATH", "data/predictions.db").strip(),
        )
