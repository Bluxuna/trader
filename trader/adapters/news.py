"""Recent crypto and macro headlines from RSS feeds."""
import logging
from calendar import timegm
from datetime import datetime, timedelta, timezone

import feedparser
import httpx

from trader.domain.models import NewsItem

log = logging.getLogger(__name__)


class RssNews:
    def __init__(self, feeds: tuple[str, ...], max_age_hours: int = 24, max_items: int = 40):
        self._feeds = feeds
        self._max_age = timedelta(hours=max_age_hours)
        self._max_items = max_items

    def fetch(self) -> list[NewsItem]:
        cutoff = datetime.now(timezone.utc) - self._max_age
        items: list[NewsItem] = []
        for url in self._feeds:
            try:
                resp = httpx.get(url, timeout=20, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"})
                resp.raise_for_status()
                feed = feedparser.parse(resp.text)
            except Exception as exc:  # one broken feed must not stop the run
                log.warning("News feed failed %s: %s", url, exc)
                continue
            source = feed.feed.get("title", url)
            for entry in feed.entries:
                published = None
                if entry.get("published_parsed"):
                    published = datetime.fromtimestamp(timegm(entry.published_parsed), timezone.utc)
                if published and published < cutoff:
                    continue
                items.append(
                    NewsItem(
                        title=entry.get("title", "").strip(),
                        source=source,
                        summary=entry.get("summary", ""),
                        published=published,
                    )
                )
        items.sort(key=lambda n: n.published or cutoff, reverse=True)
        return items[: self._max_items]
