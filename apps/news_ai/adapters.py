from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.utils import timezone

BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"


def fetch_json(url: str, headers: dict[str, str] | None = None) -> dict[str, Any]:
    request = Request(url, headers=headers or {})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


@dataclass
class BraveNewsAdapter:
    api_key: str
    fetcher: Callable[[str, dict[str, str] | None], dict[str, Any]] = fetch_json
    clock: Callable[[], datetime] = timezone.now

    def fetch_news(self, symbol: str, count: int = 10) -> list[NormalizedNewsRecord]:
        query = f"{symbol} stock news"
        url = f"{BRAVE_SEARCH_URL}?q={query}&count={count}&freshness=pd"
        headers = {"X-Subscription-Token": self.api_key, "Accept": "application/json"}

        try:
            payload = self.fetcher(url, headers)
        except (HTTPError, URLError):
            return []

        fetched_at = self.clock()
        results = (payload.get("web") or {}).get("results") or []

        return [
            NormalizedNewsRecord(
                title=result.get("title", ""),
                url=result.get("url", ""),
                source=result.get("meta_url", {}).get("hostname", "Unknown"),
                description=result.get("description", ""),
                image_url=result.get("thumbnail", {}).get("src", ""),
                api_source="brave",
                fetched_at=fetched_at,
            )
            for result in results
            if result.get("url")
        ]


@dataclass(frozen=True)
class NormalizedNewsRecord:
    title: str
    url: str
    source: str
    description: str
    image_url: str
    api_source: str
    fetched_at: datetime
    published_at: datetime | None = None
