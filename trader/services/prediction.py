"""Core Prediction agent (text-LLM engine): combines technicals, sentiment and skills into one signal."""
import json
from pathlib import Path

from trader.adapters.llm import LLMClient
from trader.domain.models import ALLOWED_ACTIONS, SentimentReport, Signal, TechSummary

ROOT = Path(__file__).resolve().parents[2]


def load_skills() -> str:
    """Every strategy file in skills/, joined into one text block."""
    files = [p for p in sorted((ROOT / "skills").glob("*.md")) if p.name != "README.md"]
    return "\n\n---\n\n".join(p.read_text() for p in files)


def load_system_prompt() -> str:
    return (ROOT / "prompts" / "prediction_agent.md").read_text() + "\n\n# Trading skills\n\n" + load_skills()


class PredictionAgent:
    def __init__(self, llm: LLMClient):
        self._llm = llm
        self._system = load_system_prompt()

    def predict(self, summary: TechSummary, sentiment: SentimentReport, timeframe: str, position: str) -> Signal:
        user = json.dumps(
            {
                "primary_timeframe": timeframe,
                "current_position": position,
                "allowed_answers": ALLOWED_ACTIONS[position],
                "technical": summary.model_dump(),
                "news_sentiment": sentiment.model_dump(),
            },
            indent=1,
        )
        data = self._llm.complete_json(self._system, user, label=f"prediction:{summary.asset}")
        # Asset and timeframe come from our code, never from the model.
        data.update(asset=summary.asset, timeframe=timeframe)
        return Signal.model_validate(data)
