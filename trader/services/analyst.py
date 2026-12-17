"""An Analyst turns market data + news + the trader's position into one Signal.

Two interchangeable engines:
- DecisionAnalyst: Gemini Decisions API, classification only, fast and very cheap (default).
- LLMAnalyst: text LLM (Gemini or Azure) that also writes reasoning.
"""
import json
from typing import Protocol

from trader.adapters.decisions import DecisionsClient
from trader.domain.models import ALLOWED_ACTIONS, NewsItem, SentimentReport, Signal, TechSummary
from trader.services.prediction import PredictionAgent, load_skills
from trader.services.sentiment import SentimentAgent


class Analyst(Protocol):
    def analyze(
        self, summary: TechSummary, news: list[NewsItem], position: str, timeframe: str
    ) -> tuple[Signal, SentimentReport]: ...


class LLMAnalyst:
    def __init__(self, sentiment_agent: SentimentAgent, prediction_agent: PredictionAgent):
        self._sentiment = sentiment_agent
        self._predictor = prediction_agent

    def analyze(self, summary, news, position, timeframe):
        sentiment = self._sentiment.analyze(summary.asset, news)
        return self._predictor.predict(summary, sentiment, timeframe, position), sentiment


SENTIMENT_OPTIONS = {
    "bullish": "Headlines are net positive for the price: ETF inflows, adoption, easing rates, good regulation.",
    "bearish": "Headlines are net negative for the price: hacks, bans, outflows, rate hikes, crackdowns.",
    "neutral": "Mixed, irrelevant, or no impactful news.",
}

ACTION_OPTIONS = {
    "NONE": {
        "BUY": "Open a long position now: the strategies show a bullish setup.",
        "SELL": "Bearish: do not buy. Open a short if the trader trades futures, otherwise stay out.",
    },
    "LONG": {
        "HOLD": "Keep the long position: the trend is intact and there is no exit signal.",
        "SELL": "Close the long position: the trend is weakening or reversing.",
    },
    "SHORT": {
        "HOLD": "Keep the short position: the downtrend is intact and there is no exit signal.",
        "BUY": "Close the short position: the downtrend is weakening or reversing.",
    },
}


class DecisionAnalyst:
    def __init__(self, client: DecisionsClient):
        self._client = client
        self._skills = load_skills()

    def analyze(self, summary, news, position, timeframe):
        asset = summary.asset
        sentiment = self._sentiment(asset, news)
        text = (
            f"# Trading strategies\n{self._skills}\n\n"
            f"# Market data for {asset} (computed by code, trust these numbers)\n"
            f"{json.dumps(summary.model_dump(), indent=1)}\n\n"
            f"# News sentiment\n{sentiment.sentiment}\n\n"
            f"# The trader's current position\n{position}\n"
        )
        questions = {
            "action": {
                "type": "choice",
                "instructions": (
                    f"Using the strategies and market data above, what should this trader do right now on the "
                    f"{timeframe} timeframe? Check the 1d trend first, then {timeframe}, then 1h for timing."
                ),
                "criteria": ACTION_OPTIONS[position],
            },
            "choppy": {
                "type": "noul",
                "instructions": f"Is the market choppy or sideways right now, with no clear edge on the {timeframe} timeframe?",
            },
        }
        answers = self._client.ask(text, questions, label=f"decision:{asset}")
        action = answers["action"]["choice"]
        if action not in ALLOWED_ACTIONS[position]:
            raise ValueError(f"Model chose {action}, not allowed for position {position}")
        choppy = float(answers["choppy"]["noul"])
        signal = Signal(
            asset=asset,
            timeframe=timeframe,
            signal=action,
            confidence=round(float(answers["action"]["probabilities"][action]) * 100),
            key_levels={
                "support": summary.support[0] if summary.support else None,
                "resistance": summary.resistance[0] if summary.resistance else None,
            },
            reasoning=f"Decision API. Choppy-market probability {choppy:.0%}.",
            choppy=choppy,
        )
        return signal, sentiment

    def _sentiment(self, asset: str, news: list[NewsItem]) -> SentimentReport:
        if not news:
            return SentimentReport()
        headlines = "\n".join(f"- [{n.source}] {n.title}" for n in news)
        questions = {
            "sentiment": {
                "type": "choice",
                "instructions": (
                    f"What is the net effect of these headlines on the price of {asset} over the next day or two? "
                    "Ignore spam, clickbait and price-prediction articles."
                ),
                "criteria": SENTIMENT_OPTIONS,
            }
        }
        answers = self._client.ask(f"Headlines:\n{headlines}", questions, label=f"sentiment:{asset}")
        return SentimentReport(sentiment=answers["sentiment"]["choice"].capitalize())
