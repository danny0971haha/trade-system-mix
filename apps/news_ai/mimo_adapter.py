from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.utils import timezone

MIMO_API_URL = "https://api.mimo.ai/v1/chat/completions"


def fetch_mimo_response(url: str, payload: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urlopen(request, timeout=60) as response:
        return json.load(response)


@dataclass
class MimoAIAdapter:
    api_key: str
    fetcher: Callable[[str, dict[str, Any], dict[str, str]], dict[str, Any]] = fetch_mimo_response
    clock: Callable[[], datetime] = timezone.now

    def analyze_symbol(self, symbol: str, news_titles: list[str], market: str = "TWSE") -> AIAnalysisResult:
        prompt = self._build_prompt(symbol, news_titles, market)
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        payload = {
            "model": "mimo-v2-pro",
            "messages": [
                {"role": "system", "content": "You are a stock market analyst. Provide concise analysis based on the given news headlines."},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": 500,
            "temperature": 0.7,
        }

        try:
            response = self.fetcher(MIMO_API_URL, payload, headers)
            content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
            return AIAnalysisResult(
                prompt=prompt,
                result=content,
                model_name="mimo-v2-pro",
                created_at=self.clock(),
                success=True,
            )
        except (HTTPError, URLError, json.JSONDecodeError) as exc:
            return AIAnalysisResult(
                prompt=prompt,
                result=f"AI analysis unavailable: {exc}",
                model_name="mimo-v2-pro",
                created_at=self.clock(),
                success=False,
            )

    def _build_prompt(self, symbol: str, news_titles: list[str], market: str) -> str:
        news_text = "\n".join(f"- {title}" for title in news_titles) if news_titles else "No recent news available."
        return (
            f"Analyze the following {market} stock ({symbol}) based on these recent news headlines:\n\n"
            f"{news_text}\n\n"
            f"Provide a brief summary of the overall sentiment and key factors affecting this stock."
        )


@dataclass(frozen=True)
class AIAnalysisResult:
    prompt: str
    result: str
    model_name: str
    created_at: datetime
    success: bool
