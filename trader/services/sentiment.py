"""News & Sentiment agent: turns raw headlines into a short structured report."""
from pathlib import Path

from trader.adapters.llm import LLMClient
from trader.domain.models import NewsItem, SentimentReport

PROMPT = Path(__file__).resolve().parents[2] / "prompts" / "news_agent.md"


class SentimentAgent:
    def __init__(self, llm: LLMClient):
        self._llm = llm
        self._system = PROMPT.read_text()

    def analyze(self, asset: str, news: list[NewsItem]) -> SentimentReport:
        if not news:
            return SentimentReport(takeaways=["No recent news available."])
        headlines = [
            {"source": n.source, "title": n.title, "summary": n.summary[:300]} for n in news
        ]
        user = f"Asset: {asset}\n\nHeadlines (JSON):\n{headlines}"
        return SentimentReport.model_validate(self._llm.complete_json(self._system, user, label=f"sentiment:{asset}"))
