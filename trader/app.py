"""Wires all parts together. Used by both the command line and the GUI."""
from dataclasses import dataclass

from trader.adapters.decisions import DecisionsClient
from trader.adapters.exchange import BinanceFutures
from trader.adapters.llm import build_llm
from trader.adapters.news import RssNews
from trader.adapters.notifier import ConsoleNotifier
from trader.adapters.storage import Storage
from trader.adapters.usage import UsageTracker
from trader.config import Settings
from trader.pipeline import Pipeline
from trader.services.analyst import DecisionAnalyst, LLMAnalyst
from trader.services.prediction import PredictionAgent
from trader.services.sentiment import SentimentAgent


@dataclass
class App:
    pipeline: Pipeline
    storage: Storage
    usage: UsageTracker


def build_app(settings: Settings) -> App:
    storage = Storage(settings.db_path)
    usage = UsageTracker(storage)
    if settings.engine == "decision":
        if not settings.gemini_api_key:
            raise SystemExit("Set GEMINI_API_KEY in .env")
        analyst = DecisionAnalyst(DecisionsClient(settings.gemini_api_key, settings.decision_model, usage.record))
    elif settings.engine == "llm":
        llm = build_llm(settings, on_usage=usage.record)
        analyst = LLMAnalyst(SentimentAgent(llm), PredictionAgent(llm))
    else:
        raise SystemExit(f"Unknown ENGINE '{settings.engine}'. Use 'decision' or 'llm'.")
    pipeline = Pipeline(settings, BinanceFutures(), RssNews(settings.news_feeds), analyst, storage, ConsoleNotifier())
    return App(pipeline, storage, usage)
