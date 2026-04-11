from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.utils import timezone

from apps.instruments.models import Instrument
from apps.news_ai.adapters import BraveNewsAdapter, NormalizedNewsRecord
from apps.news_ai.mimo_adapter import MimoAIAdapter, AIAnalysisResult
from apps.news_ai.models import NewsArticle, AISummary


class NewsService:
    def __init__(self, brave_adapter: BraveNewsAdapter | None = None):
        self.brave_adapter = brave_adapter

    def fetch_and_save_news(self, symbol: str, count: int = 10) -> list[NewsArticle]:
        instrument = Instrument.objects.get(symbol=symbol, market__in=["TWSE", "TPEX", "NYSE", "NASDAQ"])
        if not self.brave_adapter:
            return []

        records = self.brave_adapter.fetch_news(symbol, count)
        articles = []

        for record in records:
            article, created = NewsArticle.objects.get_or_create(
                instrument=instrument,
                url=record.url,
                defaults={
                    "title": record.title,
                    "source": record.source,
                    "published_at": record.published_at,
                    "description": record.description,
                    "image_url": record.image_url,
                    "api_source": record.api_source,
                },
            )
            articles.append(article)

        return articles

    def get_recent_news(self, symbol: str, days: int = 7) -> list[NewsArticle]:
        instrument = Instrument.objects.get(symbol=symbol, market__in=["TWSE", "TPEX", "NYSE", "NASDAQ"])
        cutoff = timezone.now() - timedelta(days=days)
        return list(
            NewsArticle.objects.filter(
                instrument=instrument,
                fetched_at__gte=cutoff,
            ).order_by("-published_at")[:20]
        )


class AIService:
    def __init__(self, mimo_adapter: MimoAIAdapter | None = None):
        self.mimo_adapter = mimo_adapter

    def generate_summary(self, symbol: str, article_ids: list[int] | None = None) -> AISummary | None:
        instrument = Instrument.objects.get(symbol=symbol, market__in=["TWSE", "TPEX", "NYSE", "NASDAQ"])
        if not self.mimo_adapter:
            return None

        if article_ids:
            articles = list(NewsArticle.objects.filter(id__in=article_ids, instrument=instrument))
        else:
            cutoff = timezone.now() - timedelta(days=7)
            articles = list(
                NewsArticle.objects.filter(
                    instrument=instrument,
                    fetched_at__gte=cutoff,
                ).order_by("-published_at")[:10]
            )

        news_titles = [article.title for article in articles]
        result = self.mimo_adapter.analyze_symbol(
            symbol=symbol,
            news_titles=news_titles,
            market=instrument.market,
        )

        summary = AISummary.objects.create(
            instrument=instrument,
            prompt=result.prompt,
            result=result.result,
            model_name=result.model_name,
        )

        if articles:
            summary.news_articles.set(articles)

        return summary

    def get_recent_summaries(self, symbol: str, limit: int = 5) -> list[AISummary]:
        instrument = Instrument.objects.get(symbol=symbol, market__in=["TWSE", "TPEX", "NYSE", "NASDAQ"])
        return list(
            AISummary.objects.filter(instrument=instrument)
            .order_by("-created_at")[:limit]
        )
